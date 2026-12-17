import assert from 'node:assert/strict';
import { execFile, spawn } from 'node:child_process';
import { Client } from 'pg';
import { randomInt, randomUUID } from 'node:crypto';
import { once } from 'node:events';
import { mkdtemp, readFile, writeFile, unlink, rmdir } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { after, before, test } from 'node:test';
import { setTimeout as delay } from 'node:timers/promises';
import { promisify } from 'node:util';
import { fileURLToPath } from 'node:url';
import { intake, stateName } from '../src/graph.js';
import { requestSchema } from '../src/request.js';
import { localPool, Store } from '../src/store.js';
import { runWorker } from '../src/worker.js';

const connection = process.env.ORCHESTRATOR_TEST_DATABASE_URL;
const runtimeConnection = process.env.ORCHESTRATOR_DATABASE_URL;
if (!connection || !runtimeConnection || new URL(connection).pathname !== '/kezekai_orchestrator_test'
  || new URL(runtimeConnection).pathname !== '/kezekai_orchestrator') {
  throw new Error('Set the separate local normal and test database URLs for the integration suite.');
}
const pool = localPool(connection);
const store = new Store(pool);
const runtimePool = localPool(runtimeConnection);
const actor = 'integration:operator';
const cliPath = fileURLToPath(new URL('../src/cli.js', import.meta.url));
const launcher = fileURLToPath(new URL('../../scripts/run-cli.sh', import.meta.url));
const fixture = new URL('../../test/fixtures/issue-9.json', import.meta.url);
const clarification = fileURLToPath(new URL('../../test/fixtures/clarification.json', import.meta.url));
const childEnv = { ORCHESTRATOR_DATABASE_URL: connection };
const execute = promisify(execFile);

before(async () => {
  const { rows } = await pool.query('SHOW server_version_num');
  assert.equal(Math.floor(Number(rows[0].server_version_num) / 10_000), 17);
});

after(async () => Promise.all([pool.end(), runtimePool.end()]));

const values = {
  repository: 'Olzhas-KHusain/kezekAI', labels: ['orchestrator'], classification: 'engineering',
  title: 'Integration fixture', summary: 'Simulated workflow', desiredOutcome: 'Complete the graph', acceptanceCriteria: ['Verified'],
};
function request() {
  return requestSchema.parse({ ...values, issueNumber: randomInt(100_000, 2_147_483_647), idempotencyKey: randomUUID() });
}
const tick = (runId: string) => runWorker(store, { once: true, runId, shutdown: new AbortController().signal });

async function drain(id: string, max = 12) {
  for (let step = 0; step < max; step++) {
    const current = await store.status(id);
    if (current.state.kind !== 'runnable') return current;
    await tick(id);
  }
  throw new Error('Run did not settle');
}

async function cli(...args: string[]) {
  const result = await execute(process.execPath, [cliPath, ...args], { env: childEnv, timeout: 10_000 });
  assert.equal(result.stderr, '');
  return result.stdout.trim() ? JSON.parse(result.stdout) : undefined;
}

async function failTransient(id: string) {
  const claimed = await store.claim(randomUUID(), id);
  if (claimed.kind !== 'claim') throw new Error('Expected a claim');
  await store.finish(claimed.claim, { kind: 'transient', reason: 'fixture' }, { tokens: 0, cost: 0, timeMs: 1 });
  await pool.query('UPDATE runs SET available_at = clock_timestamp() WHERE id = $1', [id]);
}

test('runtime launcher strips setup credentials before starting the CLI and worker', async () => {
  const { id } = await store.start(request(), 'happy', actor);
  const env = { ...childEnv, PATH: dirname(process.execPath) + ':/usr/bin:/bin',
    ORCHESTRATOR_SETUP_PASSWORD: 'fixture', POSTGRES_PASSWORD: 'fixture', PGPASSWORD: 'fixture' };
  for (const args of [['status', id], ['worker', '--once', '--run', id]]) {
    await assert.rejects(execute(process.execPath, [cliPath, ...args], { env }), /setup credentials must be isolated/);
    const result = await execute('/bin/sh', [launcher, ...args], { env });
    assert.equal(result.stderr, '');
  }
  assert.equal(stateName((await store.status(id)).state), 'PM');
  assert.equal((await drain(id)).state.kind, 'completed');
});

test('PostgreSQL denies cross-database connections, role switching, and credential reuse', async () => {
  const normalUrl = new URL(runtimeConnection);
  const testUrl = new URL(connection);
  for (const [source, target] of [[normalUrl, testUrl], [testUrl, normalUrl]] as const) {
    const crossDatabase = new URL(source);
    crossDatabase.pathname = target.pathname;
    const crossPassword = new URL(target);
    crossPassword.password = source.password;
    for (const [url, code] of [[crossDatabase, '42501'], [crossPassword, '28P01']] as const) {
      const client = new Client({ connectionString: url.href, ssl: false, connectionTimeoutMillis: 5_000 });
      try {
        await assert.rejects(client.connect(), { code });
      } finally {
        await client.end();
      }
    }
  }
  await assert.rejects(pool.query('SET ROLE orchestrator_runtime'), { code: '42501' });
  await assert.rejects(runtimePool.query('SET ROLE orchestrator_test_runtime'), { code: '42501' });
  const { rows } = await runtimePool.query("SELECT current_database() AS database, current_user AS role");
  assert.deepEqual(rows[0], { database: 'kezekai_orchestrator', role: 'orchestrator_runtime' });
});

test('idempotent, conflicting and concurrent starts respect the open-issue constraint', async () => {
  const input = request();
  const [first, replay] = await Promise.all([store.start(input, 'happy', actor), store.start(input, 'happy', actor)]);
  assert.equal(first.id, replay.id);
  assert.notEqual(first.duplicate, replay.duplicate);
  await assert.rejects(store.start({ ...input, title: 'Changed' }, 'happy', actor), /already bound/);
  await assert.rejects(store.start({ ...input, idempotencyKey: randomUUID() }, 'happy', actor), /open run/);
  await assert.rejects(store.start({ ...request(), labels: ['other'] }, 'happy', actor), /label/);
  await assert.rejects(store.start({ ...request(), duplicateOf: randomUUID() }, 'happy', actor), /Canonical/);
  assert.equal((await drain(first.id)).state.kind, 'completed');
  const sameIssue = await store.start({ ...input, idempotencyKey: randomUUID(), duplicateOf: first.id }, 'happy', actor);
  assert.deepEqual((await drain(sameIssue.id)).state, { kind: 'closed', reason: 'duplicate', duplicateOf: first.id });
  assert.equal((await store.events(first.id, 1))[0].sequence, 2);
});

test('clarification records the reply, fences competing operators and enforces expiry', async () => {
  const { id } = await store.start({ ...request(), desiredOutcome: undefined, acceptanceCriteria: undefined }, 'happy', actor);
  const waiting = await drain(id);
  assert.equal(waiting.state.kind, 'clarification');
  if (waiting.state.kind !== 'clarification') throw new Error('Expected clarification');
  const decision = { kind: 'answer', questionId: waiting.state.questionId,
    answer: { desiredOutcome: 'Complete the graph', acceptanceCriteria: ['Verified'] } } as const;
  const answer = { ...decision, answer: { ...decision.answer, acceptanceCriteria: ['Verified'] } };
  await assert.rejects(store.resume(id, waiting.state_version, { ...answer, questionId: randomUUID() }, actor), /No matching/);
  const replies = await Promise.allSettled([
    store.resume(id, waiting.state_version, answer, actor), store.resume(id, waiting.state_version, answer, actor),
  ]);
  assert.equal(replies.filter((reply) => reply.status === 'fulfilled').length, 1);
  assert.equal(replies.filter((reply) => reply.status === 'rejected').length, 1);
  const { rows } = await pool.query(
    'SELECT evidence FROM run_checkpoints WHERE run_id = $1 AND state_version = $2', [id, waiting.state_version + 1],
  );
  assert.deepEqual(rows[0].evidence.answer, answer.answer);
  assert.equal((await drain(id)).state.kind, 'completed');
  const final = await store.status(id);
  await assert.rejects(store.resume(id, final.state_version, { kind: 'close', reason: 'Example' }, actor), /not waiting/);

  const overdue = await store.start({ ...request(), desiredOutcome: undefined }, 'happy', actor);
  const paused = await drain(overdue.id);
  if (paused.state.kind !== 'clarification') throw new Error('Expected clarification');
  await pool.query("UPDATE runs SET wait_until = clock_timestamp() - interval '1 second' WHERE id = $1", [overdue.id]);
  await assert.rejects(store.resume(overdue.id, paused.state_version,
    { ...answer, questionId: paused.state.questionId }, actor), /No matching/);
  await tick(overdue.id);
  assert.deepEqual((await store.status(overdue.id)).state, { kind: 'closed', reason: 'clarification_expired' });
});

test('Architect asks for clarification and the updated criteria persist through completion', async () => {
  const { id } = await store.start(request(), 'architect-clarification', actor);
  const waiting = await drain(id);
  assert.equal(waiting.state.kind, 'clarification');
  if (waiting.state.kind !== 'clarification') throw new Error('Expected Architect clarification');
  assert.deepEqual(waiting.state.fields, ['acceptanceCriteria']);
  assert.equal((await store.events(id, 0)).at(-1).details.from, 'ARCHITECT');
  const criteria = [' verify restart and QA evidence '];
  await store.resume(id, waiting.state_version, {
    kind: 'answer', questionId: waiting.state.questionId, answer: { acceptanceCriteria: criteria },
  }, actor);
  const final = await drain(id);
  assert.equal(final.state.kind, 'completed');
  if (final.state.kind !== 'completed') throw new Error('Expected completed workflow');
  assert.deepEqual(final.state.context.criteria, ['verify restart and QA evidence']);
});

test('concurrent claims, failed transition rollback and stale-worker fencing', async () => {
  const input = request();
  const { id } = await store.start(input, 'happy', actor);
  const claims = await Promise.all([store.claim(randomUUID(), id), store.claim(randomUUID(), id)]);
  const claimed = claims.find((item) => item.kind === 'claim');
  assert.equal(claims.filter((item) => item.kind === 'claim').length, 1);
  if (!claimed || claimed.kind !== 'claim') throw new Error('Expected a claim');
  const { claim } = claimed;
  assert.equal(claim.id, id);
  const zero = { tokens: 0, cost: 0, timeMs: 0 };
  const prior = await store.status(id);
  await assert.rejects(store.finish(claim, { kind: 'blocked', reason: 'x'.repeat(66_000) }, zero),
    (error: unknown) => (error as { code?: string }).code === '23514');
  assert.deepEqual((await store.status(id)).budget, prior.budget);
  assert.equal((await store.status(id)).state_version, prior.state_version);
  assert.deepEqual((await store.events(id, 0)).map((event) => event.type), ['submitted', 'attempt_claimed']);

  await pool.query("UPDATE runs SET lease_until = clock_timestamp() - interval '1 second' WHERE id = $1", [id]);
  assert.equal(await store.finish(claim, intake(input), zero), false);
  assert.equal((await store.claim(randomUUID(), id)).kind, 'progress');
  await pool.query('UPDATE runs SET available_at = clock_timestamp() WHERE id = $1', [id]);
  const successor = await store.claim(randomUUID(), id);
  if (successor.kind !== 'claim') throw new Error('Expected a replacement claim');
  assert.equal(successor.claim.version, claim.version);
  assert.equal(successor.claim.epoch, claim.epoch + 1);
  assert.equal(await store.finish(claim, intake(input), zero), false);
  assert.equal(await store.finish(successor.claim, intake(input), zero), true);
  assert.equal(await store.finish(successor.claim, intake(input), zero), false);
  const end = await drain(id);
  assert.equal(end.state.kind, 'completed');
  assert.equal(end.budget.time_reserved_ms, 0);
  assert.ok(end.budget.time_charged_ms >= 30_000);
  assert.equal((await store.events(id, 0)).filter((event) => event.type === 'lease_recovered').length, 1);
});

test('transient retry is delayed, bounded and audited', async () => {
  const { id } = await store.start(request(), 'transient', actor);
  await tick(id);
  await tick(id);
  const paused = await store.status(id);
  assert.equal(stateName(paused.state), 'PM');
  await tick(id);
  assert.equal((await store.status(id)).budget.attempts_used, 2);
  await delay(1_050);
  const final = await drain(id);
  assert.equal(final.state.kind, 'completed');
  assert.equal((await store.events(id, 0)).filter((event) => event.type === 'retry_scheduled').length, 1);
});

test('human decision can recover the recorded node after exhausting automatic retry', async () => {
  const { id } = await store.start(request(), 'happy', actor);
  await tick(id);
  await failTransient(id);
  await failTransient(id);
  const escalated = await store.status(id);
  assert.equal(escalated.state.kind, 'escalated');
  if (escalated.state.kind !== 'escalated') throw new Error('Expected escalation');
  assert.equal(escalated.state.retryNode, 'PM');
  await store.resume(id, escalated.state_version, { kind: 'retry', reason: 'Fixture failure resolved' }, actor);
  assert.equal((await drain(id)).state.kind, 'completed');
  assert.equal((await store.events(id, 0)).filter((event) => event.type === 'operator_retry').length, 1);
});

test('a second operator retry is neither advertised nor accepted', async () => {
  const { id } = await store.start(request(), 'happy', actor);
  await tick(id);
  await failTransient(id);
  await failTransient(id);
  const first = await store.status(id);
  const decision = { kind: 'retry', reason: 'Retest transient fixture' } as const;
  await store.resume(id, first.state_version, decision, actor);
  await failTransient(id);
  await failTransient(id);
  const second = await store.status(id);
  if (second.state.kind !== 'escalated') throw new Error('Expected second escalation');
  assert.equal(second.state.retryNode, null);
  await assert.rejects(store.resume(id, second.state_version, decision, actor), /requires closure/);
  const recorded = await pool.query('SELECT payload FROM run_checkpoints WHERE run_id = $1 AND state_version = $2',
    [id, second.state_version]);
  assert.equal(recorded.rows[0].payload.retryNode, null);
  assert.equal((await store.events(id, 0)).filter((event) => event.type === 'operator_retry').length, 1);
  await store.resume(id, second.state_version, { kind: 'close', reason: 'Retry exhausted' }, actor);
});

test('an exhausted budget after the automatic retry removes the operator retry action', async () => {
  const { id } = await store.start(request(), 'happy', actor);
  await tick(id);
  await pool.query('UPDATE run_budgets SET attempts_used = attempt_limit - 2 WHERE run_id = $1', [id]);
  await failTransient(id);
  await failTransient(id);
  const final = await store.status(id);
  if (final.state.kind !== 'escalated') throw new Error('Expected escalation');
  assert.equal(final.remaining.attempts, 0);
  assert.equal(final.state.retryNode, null);
  await assert.rejects(store.resume(id, final.state_version, { kind: 'retry', reason: 'Retry' }, actor), /requires closure/);
});

for (const [dimension, setting] of [
  ['attempt count', 'attempts_used = attempt_limit'],
  ['cumulative execution time', 'time_charged_ms = time_limit_ms - 29999'],
  ['tokens', 'tokens_charged = token_limit - 999'],
  ['cost', 'cost_charged = cost_limit - 9999'],
]) {
  test(dimension + ' exhaustion independently blocks the next dispatch', async () => {
    const { id } = await store.start(request(), 'happy', actor);
    await tick(id);
    await pool.query('UPDATE run_budgets SET ' + setting + ' WHERE run_id = $1', [id]);
    await tick(id);
    const final = await store.status(id);
    if (final.state.kind !== 'escalated') throw new Error('Expected budget escalation');
    assert.equal(final.state.reason, 'budget_exhausted');
    assert.equal(final.state.retryNode, null);
    const attempts = await pool.query('SELECT node FROM run_attempts WHERE run_id = $1', [id]);
    assert.deepEqual(attempts.rows, [{ node: 'INTAKE' }]);
    await assert.rejects(store.resume(id, final.state_version, { kind: 'retry', reason: 'Retry' }, actor), /requires closure/);
  });
}

test('blocked and over-budget runs escalate, and operators cannot override the limits', async () => {
  for (const [scenario, reason, attempts] of [['blocked', 'mock_blocking_security_finding', 5], ['budget', 'budget_exhausted', 1]] as const) {
    const { id } = await store.start(request(), scenario, actor);
    const final = await drain(id);
    assert.equal(final.state.kind, 'escalated');
    if (final.state.kind !== 'escalated') throw new Error('Expected escalation');
    assert.equal(final.state.reason, reason);
    assert.equal(final.budget.attempts_used, attempts);
    assert.equal(final.budget.tokens_reserved, 0);
    await assert.rejects(store.resume(id, final.state_version, { kind: 'retry', reason: 'Retry' }, actor), /requires closure/);
    await store.resume(id, final.state_version, { kind: 'close', reason: 'Fixture reviewed' }, actor);
    assert.deepEqual((await store.status(id)).state, { kind: 'closed', reason: 'operator_closed' });
  }
});

test('runtime roles cannot override policy on insert or update, or change recorded evidence', async () => {
  const { rows } = await pool.query(`SELECT
    has_table_privilege(current_user, 'run_events', 'UPDATE') AS event_update,
    has_table_privilege(current_user, 'run_checkpoints', 'DELETE') AS checkpoint_delete,
    has_schema_privilege(current_user, 'public', 'CREATE') AS schema_create`);
  assert.deepEqual(rows[0], { event_update: false, checkpoint_delete: false, schema_create: false });
  const { id } = await store.start(request(), 'happy', actor);
  const { budget } = await store.status(id);
  assert.deepEqual([budget.attempt_limit, budget.repair_limit, budget.token_limit, budget.cost_limit, budget.time_limit_ms],
    [12, 1, 20_000, 1_000_000, 120_000]);
  for (const column of ['attempt_limit', 'repair_limit', 'token_limit', 'cost_limit', 'time_limit_ms']) {
    for (const rolePool of [pool, runtimePool]) {
      const grants = await rolePool.query(`SELECT has_column_privilege(current_user, 'run_budgets', $1, 'INSERT') AS insert_ok,
        has_column_privilege(current_user, 'run_budgets', $1, 'UPDATE') AS update_ok`, [column]);
      assert.deepEqual(grants.rows[0], { insert_ok: false, update_ok: false });
    }
    await assert.rejects(pool.query('INSERT INTO run_budgets (run_id, ' + column + ') VALUES ($1, 9999999)', [id]), { code: '42501' });
    await assert.rejects(pool.query('UPDATE run_budgets SET ' + column + ' = 9999999 WHERE run_id = $1', [id]), { code: '42501' });
  }
  await assert.rejects(pool.query('INSERT INTO run_budgets (run_id, attempts_used) VALUES ($1, 11)', [id]), { code: '42501' });
  assert.equal((await drain(id)).state.kind, 'completed');
});

test('invalid Unicode is rejected before persistence of requests, replies, outcomes and operator decisions', async () => {
  const input = request();
  for (const bad of ['a\u0000b', 'a\uD800b', 'a\uDC00b']) {
    await assert.rejects(store.start({ ...input, title: bad }, 'happy', actor), /valid Unicode/);
  }
  const missing = await store.start({ ...input, desiredOutcome: undefined }, 'happy', actor);
  const waiting = await drain(missing.id);
  if (waiting.state.kind !== 'clarification') throw new Error('Expected clarification');
  await assert.rejects(store.resume(missing.id, waiting.state_version, {
    kind: 'answer', questionId: waiting.state.questionId, answer: { desiredOutcome: '\uD800' },
  }, actor), /valid Unicode/);
  assert.equal((await store.status(missing.id)).state_version, waiting.state_version);
  assert.ok(!(await store.events(missing.id, 0)).some((event) => event.type === 'clarification_answered'));

  const { id } = await store.start(request(), 'happy', actor);
  const work = await store.claim(randomUUID(), id);
  if (work.kind !== 'claim') throw new Error('Expected a claim');
  const usage = { tokens: 0, cost: 0, timeMs: 1 };
  await assert.rejects(store.finish(work.claim, { kind: 'blocked', reason: 'bad\uDC00' }, usage), /Invalid PostgreSQL text/);
  await store.finish(work.claim, { kind: 'blocked', reason: 'Review required' }, usage);
  const escalated = await store.status(id);
  await assert.rejects(store.resume(id, escalated.state_version, { kind: 'close', reason: 'bad\u0000' }, actor), /valid Unicode/);
  await store.resume(id, escalated.state_version, { kind: 'close', reason: 'Reviewed 🧪' }, actor);
  assert.equal((await store.events(id, 0)).at(-1).details.operatorReason, 'Reviewed 🧪');
});

test('CLI demo recovers a killed process and completes one simulated QA repair', { timeout: 72_000 }, async (t) => {
  const interrupted = await store.start(request(), 'happy', actor);
  const abandoned = await store.claim(randomUUID(), interrupted.id);
  assert.equal(abandoned.kind, 'claim');
  await pool.query("UPDATE runs SET lease_until = clock_timestamp() - interval '1 second' WHERE id = $1", [interrupted.id]);
  const unrelated = await store.status(interrupted.id);
  const directory = await mkdtemp(join(tmpdir(), 'kezekai-issue9-test-'));
  const requestFile = join(directory, 'request.json');
  t.after(async () => { await unlink(requestFile); await rmdir(directory); });
  const input = JSON.parse(await readFile(fixture, 'utf8'));
  await writeFile(requestFile, JSON.stringify({ ...input, issueNumber: request().issueNumber, idempotencyKey: randomUUID() }));
  const { id } = await cli('start', '--request', requestFile, '--scenario', 'restart-repair');
  await cli('worker', '--once', '--run', id);
  const waiting = await cli('status', id, '--json');
  assert.equal(waiting.state.kind, 'clarification');
  await cli('resume', id, '--version', String(waiting.state_version), '--question', waiting.state.questionId, '--answer', clarification);
  await cli('worker', '--once', '--run', id);
  await cli('worker', '--once', '--run', id);
  await cli('worker', '--once', '--run', id);
  const beforeKill = await store.status(id);
  assert.equal(stateName(beforeKill.state), 'DEVELOPER');

  const child = spawn(process.execPath, [cliPath, 'worker', '--once', '--run', id], { env: childEnv, stdio: 'ignore' });
  const exited = once(child, 'exit');
  t.after(() => { if (child.exitCode === null && child.signalCode === null) child.kill('SIGKILL'); });
  for (let index = 0; index < 100 && !(await store.status(id)).lease_owner; index++) await delay(50);
  assert.ok((await store.status(id)).lease_owner);
  assert.ok(child.kill('SIGKILL'));
  assert.deepEqual(await exited, [null, 'SIGKILL']);
  assert.equal((await store.status(id)).state_version, beforeKill.state_version);

  const replacement = spawn(process.execPath, [cliPath, 'worker', '--run', id], { env: childEnv, stdio: 'ignore' });
  const replacementExit = once(replacement, 'exit');
  try {
    const deadline = Date.now() + 55_000;
    while (Date.now() < deadline && (await store.status(id)).state.kind === 'runnable') await delay(250);
    const final = await cli('status', id, '--json');
    assert.equal(final.state.kind, 'completed');
    assert.equal(final.state.context.candidateId, 'simulated-candidate-2');
    assert.equal(final.budget.repairs_used, 1);
    assert.equal(final.budget.time_reserved_ms, 0);
    assert.equal(final.usageMode, 'simulated');
    const events = await cli('events', id, '--json');
    const recovered = events.find((event: { type: string }) => event.type === 'lease_recovered');
    const repair = events.find((event: { type: string }) => event.type === 'qa_repair_scheduled');
    assert.equal(recovered.state_version, beforeKill.state_version);
    assert.ok(recovered.sequence < repair.sequence);
    assert.ok(events.some((event: { type: string }) => event.type === 'clarification_answered'));
    assert.equal(events.at(-1).details.to, 'COMPLETED');
    assert.deepEqual(await store.status(interrupted.id), unrelated);
    t.diagnostic(JSON.stringify({ runId: id, usageMode: final.usageMode, recoveredAt: recovered.sequence,
      qaRepairAt: repair.sequence, completedAt: events.at(-1).sequence, attempts: final.budget.attempts_used,
      tokens: final.budget.tokens_charged, costMicrodollars: final.budget.cost_charged }));
  } finally {
    replacement.kill('SIGTERM');
    const hardStop = setTimeout(() => replacement.kill('SIGKILL'), 2_000);
    try { await replacementExit; } finally { clearTimeout(hardStop); }
  }
});
