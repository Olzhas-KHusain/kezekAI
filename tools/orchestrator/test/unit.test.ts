import assert from 'node:assert/strict';
import { randomUUID } from 'node:crypto';
import { test } from 'node:test';
import { closed, intake, parseAgentResult, parseState, runnable, transition, type Field } from '../src/graph.js';
import { executeMock, reserveFor } from '../src/mock-agents.js';
import { answerSchema, reasonSchema, requestDigest, requestSchema } from '../src/request.js';
import { localPool } from '../src/store.js';

const base = {
  idempotencyKey: 'unit', repository: 'Olzhas-KHusain/kezekAI', issueNumber: 9,
  labels: ['orchestrator', 'qa'], classification: 'engineering', title: 'Stage 1',
  summary: 'Unit fixture', desiredOutcome: 'Durable run', acceptanceCriteria: ['Trace verified'],
};
const request = requestSchema.parse(base);
const questionId = randomUUID();
const options = { questionId, rounds: 0, repairAvailable: true };

test('persistable strings reject NUL and lone surrogates but accept valid supplementary characters', () => {
  for (const bad of ['a\u0000b', 'a\uD800b', 'a\uDC00b']) {
    assert.equal(requestSchema.safeParse({ ...base, labels: [bad] }).success, false);
    assert.equal(requestSchema.safeParse({ ...base, idempotencyKey: bad }).success, false);
    assert.equal(answerSchema.safeParse({ acceptanceCriteria: [bad] }).success, false);
    assert.equal(reasonSchema.safeParse(bad).success, false);
    assert.equal(parseAgentResult({ kind: 'qa_repair', candidateId: 'candidate', finding: bad }).success, false);
    assert.equal(parseAgentResult({ kind: 'candidate', id: bad, summary: 'Synthetic' }).success, false);
  }
  assert.equal(requestSchema.safeParse({ ...base, title: 'Verified 🧪' }).success, true);
  assert.equal(reasonSchema.safeParse('Verified 🧪').success, true);
});

test('request and answer validation reject unknown fields and invalid input', () => {
  assert.equal(request.repository, 'olzhas-khusain/kezekai');
  assert.deepEqual(request.labels, ['orchestrator', 'qa']);
  assert.equal(requestSchema.safeParse({ ...base, issueNumber: 0 }).success, false);
  assert.equal(requestSchema.safeParse({ ...base, repository: 'invalid' }).success, false);
  assert.equal(requestSchema.safeParse({ ...base, title: ' ' }).success, false);
  assert.equal(requestSchema.safeParse({ ...base, credentials: 'anything' }).success, false);
  assert.equal(answerSchema.safeParse({}).success, false);
  assert.equal(answerSchema.safeParse({ acceptanceCriteria: ['Trace verified'] }).success, true);
  assert.equal(answerSchema.safeParse({ acceptanceCriteria: ['Trace verified'], issueNumber: 1 }).success, false);
});

test('normalized request digest ignores label order and binds the scenario', () => {
  const reordered = requestSchema.parse({ ...base, labels: ['qa', 'orchestrator', 'qa'], title: 'Stage 1 ' });
  assert.equal(requestDigest(request, 'happy'), requestDigest(reordered, 'happy'));
  assert.notEqual(requestDigest(request, 'happy'), requestDigest(request, 'repair'));
});

test('intake classifies eligible, product, unnecessary, duplicate and owner-decision cases', () => {
  assert.deepEqual(intake(request), { kind: 'eligible' });
  assert.deepEqual(intake({ ...request, classification: 'product' }), { kind: 'ineligible', reason: 'product_scope' });
  assert.deepEqual(intake({ ...request, necessity: 'unnecessary' }), { kind: 'ineligible', reason: 'unnecessary' });
  assert.deepEqual(intake({ ...request, duplicateOf: questionId }), { kind: 'duplicate', runId: questionId });
  assert.deepEqual(transition(runnable('INTAKE'), intake({ ...request, duplicateOf: questionId }), options),
    { kind: 'closed', reason: 'duplicate', duplicateOf: questionId });
  assert.deepEqual(transition(runnable('INTAKE'), intake({ ...request, classification: 'product' }), options), closed('product_scope'));
  assert.equal(transition(runnable('INTAKE'), intake({ ...request, necessity: 'owner_decision' }), options).kind, 'escalated');
});

test('clarification is versioned in a checkpoint and stops after two rounds', () => {
  const outcome = intake({ ...request, acceptanceCriteria: undefined });
  assert.deepEqual(transition(runnable('INTAKE'), outcome, options),
    { kind: 'clarification', questionId, fields: ['acceptanceCriteria'], context: {} });
  const architect = runnable('ARCHITECT');
  const ask = { kind: 'clarify', fields: ['desiredOutcome'] as Field[] } as const;
  assert.equal(transition(architect, ask, { ...options, rounds: 1 }).kind, 'clarification');
  assert.deepEqual(transition(architect, ask, { ...options, rounds: 2 }),
    { kind: 'escalated', reason: 'clarification_limit', retryNode: null, context: {} });
});

test('eligible transition follows PM, architecture, generation and QA', () => {
  const pm = transition(runnable('INTAKE'), { kind: 'eligible' }, options);
  assert.deepEqual(pm, runnable('PM'));
  const architect = transition(runnable('PM'), { kind: 'pm', scope: 'Demo', criteria: ['Trace'] }, options);
  assert.deepEqual(architect, runnable('ARCHITECT', { scope: 'Demo', criteria: ['Trace'] }));
  const dev = transition(runnable('ARCHITECT'), { kind: 'architecture', plan: 'Plan', checks: ['Check'] }, options);
  assert.deepEqual(dev, runnable('DEVELOPER', { plan: 'Plan', checks: ['Check'] }));
  const qa = transition(runnable('DEVELOPER'), { kind: 'candidate', id: 'fixture', summary: 'Synthetic' }, options);
  assert.deepEqual(qa, runnable('QA_SECURITY', { candidateId: 'fixture', changeSummary: 'Synthetic' }));
  assert.deepEqual(transition(runnable('QA_SECURITY', { candidateId: 'fixture' }), { kind: 'qa_pass', candidateId: 'fixture' }, options),
    { kind: 'completed', context: { candidateId: 'fixture' } });
});

test('QA demands the correct candidate and allows only one repair', () => {
  const qa = runnable('QA_SECURITY', { candidateId: 'first' });
  const repair = { kind: 'qa_repair', candidateId: 'first', finding: 'Missing check' } as const;
  assert.deepEqual(transition(qa, repair, options), runnable('DEVELOPER', { candidateId: 'first', finding: 'Missing check' }));
  assert.equal(transition(qa, repair, { ...options, repairAvailable: false }).kind, 'escalated');
  assert.equal(transition(qa, { kind: 'qa_pass', candidateId: 'wrong' }, options).kind, 'escalated');
  assert.equal(transition(runnable('DEVELOPER', { candidateId: 'first' }), { kind: 'candidate', id: 'first', summary: 'Stale' }, options).kind, 'escalated');
});

test('malformed, wrong-node and blocking output escalate, with recovery only for transient outcomes', () => {
  assert.equal(parseAgentResult({ kind: 'qa_pass' }).success, false);
  assert.equal(parseAgentResult({ kind: 'pm', scope: 'x', criteria: ['y'], unsafe: 'z' }).success, false);
  assert.equal(transition(runnable('PM'), { kind: 'qa_pass', candidateId: 'wrong' }, options).kind, 'escalated');
  assert.equal(transition(runnable('PM'), { kind: 'malformed' }, options).kind, 'escalated');
  assert.deepEqual(transition(runnable('PM'), { kind: 'blocked', reason: 'blocked' }, options),
    { kind: 'escalated', reason: 'blocked', retryNode: null, context: {} });
  assert.deepEqual(transition(runnable('PM'), { kind: 'transient', reason: 'retryable' }, options),
    { kind: 'escalated', reason: 'retryable', retryNode: 'PM', context: {} });
  assert.throws(() => parseState({ kind: 'runnable', node: 'PRODUCTION', context: {} }));
  assert.throws(() => parseState({ kind: 'completed', context: {} }));
});

test('mock adapters produce repeatable results and honor cancellation', async () => {
  const input = { state: runnable('PM'), request, scenario: 'transient', visitAttempt: 2, repairsUsed: 0, clarificationRounds: 0 } as const;
  const signal = new AbortController().signal;
  const result = await executeMock(input, signal);
  assert.deepEqual(result, await executeMock(input, signal));
  assert.equal(parseAgentResult(result.output).success, true);
  assert.deepEqual(reserveFor({ ...input, scenario: 'budget' }, 30_000), { tokens: 25_000, cost: 10_000, timeMs: 30_000 });
  await assert.rejects(executeMock(input, AbortSignal.abort()));
});

test('runtime connection validation rejects nonlocal hosts, setup users, other databases and URL overrides', () => {
  for (const url of [
    'postgresql://orchestrator_runtime:example@example.com:55439/kezekai_orchestrator',
    'postgresql://orchestrator_setup:example@127.0.0.1:55439/kezekai_orchestrator',
    'postgresql://orchestrator_runtime:example@127.0.0.1:5432/kezekai_orchestrator',
    'postgresql://orchestrator_runtime:example@127.0.0.1:55439/product',
    'postgresql://orchestrator_runtime:example@127.0.0.1:55439/kezekai_orchestrator_test',
    'postgresql://orchestrator_test_runtime:example@127.0.0.1:55439/kezekai_orchestrator',
    'postgresql://orchestrator_runtime:example@127.0.0.1:55439/kezekai_orchestrator?host=elsewhere',
  ]) {
    assert.throws(() => localPool(url), /loopback/);
  }
});
