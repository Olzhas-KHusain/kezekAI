import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { randomUUID } from 'node:crypto';
import { mkdtemp, readFile, rm, symlink, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { runnable, transition } from '../src/graph.js';
import { requireFixture } from '../src/stage2/adapters.js';
import { parseCompletedTurn } from '../src/stage2/codex-contract.js';
import { demoPath, fixtureCost, schemas } from '../src/stage2/contracts.js';
import { readIssue } from '../src/stage2/github.js';
import { FixtureWorkspace } from '../src/stage2/workspace.js';

const root = fileURLToPath(new URL('../../../../', import.meta.url));
const request = { repository: 'olzhas-khusain/kezekai', classification: 'engineering', issueNumber: 9 } as const;
const issue = { id: 900, number: 9, state: 'open', updated_at: '2026-12-14T00:00:00Z', labels: [{ name: 'orchestrator' }],
  title: 'Engineering fixture', body: 'Untrusted issue text', repository_url: 'https://api.github.com/repos/Olzhas-KHusain/kezekAI' };

test('real modes are denied and the CLI rejects live mode without opening a connection', () => {
  for (const mode of ['live', 'real', 'codex']) assert.throws(() => requireFixture(mode), /disabled/);
  assert.doesNotThrow(() => requireFixture('fixture'));
  const cli = fileURLToPath(new URL('../src/cli.js', import.meta.url));
  assert.throws(() => execFileSync(process.execPath, [cli, 'worker', '--mode', 'live'], {
    env: { ORCHESTRATOR_DATABASE_URL: 'postgresql://orchestrator_runtime:placeholder@127.0.0.1:55439/kezekai_orchestrator' },
    stdio: 'pipe',
  }), (error: unknown) => (error as { stderr: Buffer }).stderr.toString().includes('Live execution is disabled'));
});

test('GitHub intake uses an anonymous fixed GET and retains a digest instead of issue text', async () => {
  const transport: typeof fetch = async (url, opts) => {
    assert.equal(url, 'https://api.github.com/repos/olzhas-khusain/kezekai/issues/9');
    assert.equal(opts?.method, 'GET');
    assert.equal(opts?.redirect, 'error');
    assert.equal(new Headers(opts?.headers).get('authorization'), null);
    return Response.json(issue);
  };
  const snapshot = await readIssue(request, transport);
  assert.equal(snapshot.id, 900);
  assert.match(snapshot.digest, /^[0-9a-f]{64}$/);
  assert.equal(JSON.stringify(snapshot).includes(issue.body), false);
  const changed = await readIssue(request, async () => Response.json({ ...issue, body: 'Changed scope' }));
  assert.notEqual(snapshot.digest, changed.digest);
});

test('GitHub intake denies product scope, redirects, wrong repositories and numbers, closed issues and PRs', async () => {
  for (const invalid of [
    { ...issue, labels: [] }, { ...issue, number: 11 }, { ...issue, state: 'closed' },
    { ...issue, pull_request: {} }, { ...issue, repository_url: 'https://api.github.com/repos/other/project' },
  ]) await assert.rejects(readIssue(request, async () => Response.json(invalid)));
  await assert.rejects(readIssue({ ...request, classification: 'product' }, async () => assert.fail('network used')));
  await assert.rejects(readIssue(request, async () => new Response(null, { status: 302 })));
  await assert.rejects(readIssue(request, async () => new Response('x'.repeat(128 * 1024 + 1))), /input limit/);
});

const complete = JSON.stringify({ type: 'turn.completed',
  usage: { input_tokens: 60, cached_input_tokens: 10, output_tokens: 20, reasoning_output_tokens: 5 } });

test('fixture Codex output distinguishes cache and reasoning and rejects unknown or incomplete usage', () => {
  const result = parseCompletedTurn(complete, '{"kind":"change","summary":"Fixture"}');
  assert.deepEqual(result.usage, { input: 60, cached: 10, output: 20, reasoning: 5 });
  assert.equal(fixtureCost(result.usage.input, result.usage.cached, result.usage.output), 270);
  for (const invalid of ['', '{"type":"turn.failed"}', complete + '\n' + complete,
    complete.replace('"cached_input_tokens":10', '"cached_input_tokens":61'), complete + '\n{"type":"error"}']) {
    assert.throws(() => parseCompletedTurn(invalid, '{}'));
  }
  assert.throws(() => parseCompletedTurn(complete, 'x'.repeat(16 * 1024 + 1)), /envelope/);
});

test('role schemas reject cross-node output, arbitrary check commands, path escapes, and malformed text', () => {
  assert.equal(schemas.PM.safeParse({ kind: 'qa_pass', candidateId: '1'.repeat(40) }).success, false);
  assert.equal(schemas.ARCHITECT.safeParse({ kind: 'architecture', plan: 'Plan',
    paths: ['../outside'], checks: ['demo-content'] }).success, false);
  assert.equal(schemas.ARCHITECT.safeParse({ kind: 'architecture', plan: 'Plan',
    paths: [demoPath], checks: ['shell'] }).success, false);
  assert.equal(schemas.DEVELOPER.safeParse({ kind: 'change', summary: 'bad\u0000' }).success, false);
  assert.equal(schemas.DEVELOPER.safeParse({ kind: 'change', summary: 'bad\uD800' }).success, false);
  assert.equal(schemas.DEVELOPER.safeParse({ kind: 'change', summary: 'safe', candidateId: '1'.repeat(40) }).success, false);
});

test('PM clarification is available in Stage 2 without changing the Stage 1 transition', () => {
  const questionId = randomUUID();
  const current = runnable('PM');
  const options = { questionId, rounds: 0, repairAvailable: true };
  const outcome = schemas.PM.parse({ kind: 'clarify', fields: ['acceptanceCriteria'] });
  assert.equal(transition(current, outcome, options).kind, 'escalated');
  assert.deepEqual(transition(current, outcome, { ...options, allowPmClarification: true }),
    { kind: 'clarification', questionId, fields: ['acceptanceCriteria'], context: {} });
});

test('trusted Git creates a tree outside the checkout, rejects path and link violations, and verifies restored bytes', async (t) => {
  const scratch = await mkdtemp(join(tmpdir(), 'kezekai-stage2-unit-'));
  t.after(() => rm(scratch, { recursive: true, force: true }));
  const workspace = await FixtureWorkspace.open(root, scratch);
  await assert.rejects(FixtureWorkspace.open(root, root), /outside the source checkout/);
  const base = workspace.baseSha();
  const original = await readFile(join(root, 'AGENTS.md'));
  await assert.rejects(workspace.candidate(base, undefined, async (path) => {
    await writeFile(join(path, 'AGENTS.md'), 'Out of scope');
  }), /out-of-scope filesystem change/);
  await assert.rejects(workspace.candidate(base, undefined, async (path) => {
    await symlink(join(root, 'AGENTS.md'), join(path, demoPath));
  }), /unsupported file or link/);
  const candidate = await workspace.candidate(base, undefined, async (path) => {
    await writeFile(join(path, demoPath), '# Stage 2 fixture\n\nVerified by the independent check.\n');
  });
  assert.equal((await workspace.verify(base, candidate)).passed, true);
  await writeFile(join(scratch, candidate), 'Tampered');
  await assert.rejects(workspace.verify(base, candidate), /does not match/);
  assert.deepEqual(await readFile(join(root, 'AGENTS.md')), original);
  assert.equal(workspace.baseSha(), base);
});

test('an approved edit cannot hide out-of-scope files ignored by Git', async (t) => {
  const scratch = await mkdtemp(join(tmpdir(), 'kezekai-stage2-ignored-'));
  t.after(() => rm(scratch, { recursive: true, force: true }));
  const workspace = await FixtureWorkspace.open(root, scratch);
  await assert.rejects(workspace.candidate(workspace.baseSha(), undefined, async (path) => {
    await writeFile(join(path, demoPath), '# Approved fixture\n');
    await writeFile(join(path, 'tools/orchestrator/.env'), 'test-only ignored content\n');
  }), /out-of-scope filesystem change/);
});
