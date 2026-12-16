import assert from 'node:assert/strict';
import childProcess, { execFileSync, type SpawnOptions } from 'node:child_process';
import { randomUUID } from 'node:crypto';
import { mkdir, mkdtemp, readFile, readdir, rm, symlink, truncate, writeFile } from 'node:fs/promises';
import { syncBuiltinESMExports } from 'node:module';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { test, type TestContext } from 'node:test';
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

async function archiveFixture(t: TestContext, fileBytes: number) {
  const area = await mkdtemp(join(tmpdir(), 'kezekai-stage2-archive-'));
  t.after(() => rm(area, { recursive: true, force: true }));
  const source = join(area, 'source');
  const scratch = join(area, 'scratch');
  await mkdir(source);
  await mkdir(scratch, { mode: 0o700 });
  await mkdir(join(source, 'tools', 'orchestrator'), { recursive: true });
  await writeFile(join(source, 'tools', 'orchestrator', 'README.md'), 'Fixture archive\n');
  await mkdir(dirname(join(source, demoPath)), { recursive: true });
  await writeFile(join(dirname(join(source, demoPath)), 'README.md'), 'Fixture archive\n');
  await writeFile(join(source, '.gitignore'), 'tools/orchestrator/.env\n');
  const payload = join(source, 'payload.bin');
  await writeFile(payload, '');
  const chunkBytes = 10 * 1024 * 1024;
  await truncate(payload, Math.min(fileBytes, chunkBytes));
  for (let offset = chunkBytes; offset < fileBytes; offset += chunkBytes) {
    const part = join(source, `payload-${offset}.bin`);
    await writeFile(part, '');
    await truncate(part, Math.min(chunkBytes, fileBytes - offset));
  }
  const git = (...args: string[]) => execFileSync('/usr/bin/git', args, { cwd: source, stdio: 'pipe',
    env: { PATH: '/usr/bin:/bin', GIT_CONFIG_NOSYSTEM: '1', GIT_CONFIG_GLOBAL: '/dev/null' } });
  git('init', '--template=');
  git('add', '--all');
  git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid', 'commit', '-qm', 'Archive fixture');
  return { scratch, workspace: await FixtureWorkspace.open(source, scratch) };
}

test('a large archive supports candidate creation and independent verification without relaxing scope checks', async (t) => {
  const { workspace, scratch } = await archiveFixture(t, 140 * 1024 * 1024);
  const base = workspace.baseSha();
  const edit = (path: string) => writeFile(join(path, demoPath), '# Stage 2 fixture\n\nVerified by the independent check.\n');
  const candidate = await workspace.candidate(base, undefined, edit);
  assert.equal((await workspace.verify(base, candidate)).passed, true);
  await assert.rejects(workspace.candidate(base, undefined, async (path) => {
    await edit(path);
    await writeFile(join(path, 'tools/orchestrator/.env'), 'Ignored fixture change');
  }), /out-of-scope filesystem change/);
  await assert.rejects(workspace.candidate(base, undefined, async (path) => {
    await edit(path);
    await writeFile(join(path, 'payload.bin'), 'Out-of-scope fixture change');
  }), /out-of-scope filesystem change/);
  assert.deepEqual(await readdir(scratch), [candidate]);
});

test('archive byte overflow removes the partial snapshot before the edit can run', async (t) => {
  const { workspace, scratch } = await archiveFixture(t, 256 * 1024 * 1024);
  await assert.rejects(workspace.candidate(workspace.baseSha(), undefined, async () => {
    assert.fail('Edit must not run after archive overflow');
  }), /archive exceeded its byte limit/);
  assert.deepEqual(await readdir(scratch), []);
});

test('an export failure removes the snapshot without running the edit', async (t) => {
  const { workspace, scratch } = await archiveFixture(t, 1);
  await assert.rejects(workspace.candidate('0'.repeat(40), undefined, async () => {
    assert.fail('Edit must not run after export failure');
  }), /archive (export|transfer) failed/);
  assert.deepEqual(await readdir(scratch), []);
});

for (const reason of ['extraction failure', 'transfer timeout', 'fixture cancellation'] as const) {
  test(`archive ${reason} stops both children and removes scratch data`, async (t) => {
    const { workspace, scratch } = await archiveFixture(t, 5 * 1024 * 1024);
    const deadline = new AbortController();
    const cancelled = new Error('Fixture deadline expired');
    const children: ReturnType<typeof childProcess.spawn>[] = [];
    const spawn = childProcess.spawn;
    if (reason === 'transfer timeout') t.mock.timers.enable({ apis: ['setTimeout'] });
    const hook = t.mock.method(childProcess, 'spawn', (command: string, args: string[], options: SpawnOptions) => {
      const child = command === '/usr/bin/tar'
        ? reason === 'extraction failure' ? spawn('/usr/bin/false', [], options) : spawn('/bin/sleep', ['60'], options)
        : spawn(command, args, options);
      children.push(child);
      if (command === '/usr/bin/tar') queueMicrotask(() => {
        if (reason === 'transfer timeout') t.mock.timers.tick(15_000);
        if (reason === 'fixture cancellation') deadline.abort(cancelled);
      });
      return child;
    });
    syncBuiltinESMExports();
    try {
      const base = workspace.baseSha();
      if (reason === 'fixture cancellation') {
        await assert.rejects(workspace.verify(base, '1'.repeat(40), deadline.signal), cancelled);
      } else {
        await assert.rejects(workspace.candidate(base, undefined, async () => {
          assert.fail('Edit must not run after a failed archive transfer');
        }), reason === 'transfer timeout' ? /archive transfer timed out/ : /archive (extraction|transfer) failed/);
      }
      assert.equal(children.length, 2);
      assert.ok(children.every((child) => child.exitCode !== null || child.signalCode !== null));
      assert.deepEqual(await readdir(scratch), []);
    } finally {
      hook.mock.restore();
      syncBuiltinESMExports();
    }
  });
}
