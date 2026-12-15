import { writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { type Outcome } from '../graph.js';
import { executeMock } from '../mock-agents.js';
import { WorkflowError, type CandidateEvidence, type Claim, type Store } from '../store.js';
import { parseCompletedTurn } from './codex-contract.js';
import { demoPath, fixtureEstimate, schemas } from './contracts.js';
import type { FixtureWorkspace } from './workspace.js';

async function fixtureResult(store: Store, claim: Claim, value: unknown, signal: AbortSignal) {
  signal.throwIfAborted();
  await store.reserveRequest(claim, 1, fixtureEstimate);
  signal.throwIfAborted();
  const events = JSON.stringify({ type: 'turn.completed', usage: { input_tokens: fixtureEstimate.input,
    cached_input_tokens: 10, output_tokens: 20, reasoning_output_tokens: 5 } });
  const result = parseCompletedTurn(events, JSON.stringify(value));
  await store.settleRequest(claim, 1, result.usage);
  return result.output;
}

interface FixtureResult {
  outcome: Outcome;
  evidence?: CandidateEvidence;
}

async function executeFixture(store: Store, claim: Claim, workspace: FixtureWorkspace, signal: AbortSignal): Promise<FixtureResult> {
  const { execution, state, request } = claim;
  if (!execution || state.node === 'INTAKE') throw new Error('Fixture adapter requires a pinned agent attempt.');
  const { baseSha } = execution;
  switch (state.node) {
    case 'PM': {
      const outcome = await fixtureResult(store, claim,
        { kind: 'pm', scope: request.desiredOutcome, criteria: request.acceptanceCriteria }, signal);
      return { outcome: schemas.PM.parse(outcome) };
    }
    case 'ARCHITECT': {
      const result = schemas.ARCHITECT.parse(await fixtureResult(store, claim,
        { kind: 'architecture', plan: 'Prepare the isolated demo document.', paths: [demoPath], checks: ['demo-content'] }, signal));
      return { outcome: result };
    }
    case 'DEVELOPER': {
      const result = schemas.DEVELOPER.parse(await fixtureResult(store, claim,
        { kind: 'change', summary: 'Prepared the fixture document.' }, signal));
      if (result.kind === 'blocked') return { outcome: result };
      const previous = state.context.candidateId;
      const candidateId = await workspace.candidate(baseSha, previous, async (path) => {
        signal.throwIfAborted();
        await writeFile(join(path, demoPath), claim.repairsUsed
          ? '# Stage 2 fixture\n\nVerified by the independent check.\n' : '# Stage 2 fixture\n',
        { flag: previous ? 'w' : 'wx', mode: 0o644 });
      }, signal);
      return { outcome: { kind: 'candidate', id: candidateId, summary: result.summary } };
    }
    case 'QA_SECURITY': {
      const candidateId = state.context.candidateId;
      if (!candidateId) throw new Error('Candidate is missing from the checkpoint.');
      const check = await workspace.verify(baseSha, candidateId, signal);
      const proposed = schemas.QA_SECURITY.parse(await fixtureResult(store, claim,
        { kind: 'qa_pass', candidateId }, signal));
      const outcome = !check.passed && proposed.kind === 'qa_pass' && proposed.candidateId === candidateId
        ? { kind: 'qa_repair' as const, candidateId, finding: 'Independent demo-content check failed.' } : proposed;
      return { outcome, evidence: { candidateId, checks: [check] } };
    }
  }
}

export const adapterRegistry = {
  stage1: executeMock,
  fixture: executeFixture,
} as const;

export function requireFixture(mode: string) {
  if (mode !== 'fixture') throw new WorkflowError('Live execution is disabled. The only Stage 2 mode is fixture.');
}
