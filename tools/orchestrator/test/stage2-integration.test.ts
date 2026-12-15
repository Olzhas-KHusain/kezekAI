import assert from 'node:assert/strict';
import { randomInt, randomUUID } from 'node:crypto';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { after, before, test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { setTimeout as delay } from 'node:timers/promises';
import type { QueryResult } from 'pg';
import { requestSchema } from '../src/request.js';
import { readIssue } from '../src/stage2/github.js';
import { FixtureWorkspace } from '../src/stage2/workspace.js';
import { localPool, Store, type Claim } from '../src/store.js';
import { runWorker } from '../src/worker.js';

const url = process.env.ORCHESTRATOR_TEST_DATABASE_URL;
if (!url || new URL(url).pathname !== '/kezekai_orchestrator_test') throw new Error('Use a disposable Stage 1 and Stage 2 test database.');
const pool = localPool(url);
const store = new Store(pool, 'fixture');
const legacy = new Store(pool);
const source = fileURLToPath(new URL('../../../../', import.meta.url));
let scratch: string;
let workspace: FixtureWorkspace;

before(async () => {
  assert.equal(Math.floor(Number((await pool.query('SHOW server_version_num')).rows[0].server_version_num) / 10_000), 17);
  scratch = await mkdtemp(join(tmpdir(), 'kezekai-stage2-db-'));
  workspace = await FixtureWorkspace.open(source, scratch);
});
after(async () => {
  await pool.end();
  if (scratch) await rm(scratch, { recursive: true, force: true });
});

const actor = 'integration:stage2';
const zero = { tokens: 0, cost: 0, timeMs: 1 };
const usage = { input: 60, cached: 10, output: 20, reasoning: 5 };
async function start() {
  const request = requestSchema.parse({ repository: 'Olzhas-KHusain/kezekAI', issueNumber: randomInt(100_000, 2_147_483_647),
    idempotencyKey: randomUUID(), labels: ['orchestrator'], classification: 'engineering', title: 'Simulation',
    summary: 'Approved fixture', desiredOutcome: 'Verify fixture execution', acceptanceCriteria: ['Candidate is verified'] });
  const issue = await readIssue(request, async () => Response.json({
    id: request.issueNumber, number: request.issueNumber, state: 'open', updated_at: '2026-12-14T00:00:00Z',
    labels: [{ name: 'orchestrator' }], title: request.title, body: null,
    repository_url: 'https://api.github.com/repos/Olzhas-KHusain/kezekAI',
  }));
  return store.start(request, 'happy', actor, { issue, baseSha: workspace.baseSha() });
}

async function tick(runId: string, options: { verifyIssue?: (claim: Claim) => Promise<boolean> } = {}) {
  await runWorker(store, { once: true, runId, fixture: workspace, shutdown: new AbortController().signal, ...options });
}

async function claimPm(id: string) {
  await tick(id);
  const claimed = await store.claim(randomUUID(), id);
  if (claimed.kind !== 'claim') throw new Error('Expected a fixture claim.');
  assert.equal(claimed.claim.state.node, 'PM');
  return claimed.claim;
}

test('full fixture run preserves Stage 1 isolation and repairs a failed independent check on a new tree', async (t) => {
  const { id } = await start();
  assert.deepEqual(await legacy.claim(randomUUID(), id), { kind: 'idle' });
  for (let step = 0; step < 10; step++) {
    if ((await store.status(id)).state.kind !== 'runnable') break;
    await tick(id);
  }
  const status = await legacy.status(id);
  assert.equal(status.state.kind, 'completed');
  assert.equal(status.executionMode, 'fixture');
  assert.equal(status.usageMode, 'simulated');
  assert.deepEqual(status.fixtureUsage, { tokens: 480, cost: 1620, measuredTokens: 480, pricedCost: 1620, unknown: 0, settled: 6 });
  assert.equal(status.budget.tokens_charged, 0);
  assert.equal(status.remaining.tokens, 19_520);
  assert.equal(status.budget.repairs_used, 1);
  const events = await store.events(id, 0);
  const repair = events.find(({ type }) => type === 'qa_repair_scheduled');
  const complete = events.at(-1);
  assert.equal(repair?.details.verification.checks[0].passed, false);
  assert.equal(complete?.details.verification.checks[0].passed, true);
  assert.notEqual(repair?.details.verification.candidateId, complete?.details.verification.candidateId);
  t.diagnostic(JSON.stringify({ id, tree: complete?.details.verification.candidateId, usageMode: status.usageMode,
    tokens: status.fixtureUsage?.measuredTokens, costMicrodollars: status.fixtureUsage?.pricedCost }));
});

test('fixture request admission independently enforces token and cost ceilings without dispatch', async () => {
  const { id } = await start();
  const claim = await claimPm(id);
  await assert.rejects(store.reserveRequest(claim, 1, { input: 20_000, outputLimit: 1 }), /remaining budget/);
  await assert.rejects(store.reserveRequest(claim, 1, { input: 1, outputLimit: 14_000 }), /remaining budget/);
  await assert.rejects(pool.query(`INSERT INTO stage2_requests
    (run_id, attempt_number, ordinal, input_tokens, output_limit, reserved_cost)
    VALUES ($1, $2, 1, 20000, 1, 40008)`, [id, claim.attemptNumber]), { code: '23514' });
  assert.equal((await pool.query('SELECT count(*)::int AS total FROM stage2_requests WHERE run_id = $1', [id])).rows[0].total, 0);
});

test('concurrent budget reservations are serialized and duplicate dispatch and settlement are rejected', async () => {
  const { id } = await start();
  const claim = await claimPm(id);
  const estimate = { input: 9000, outputLimit: 1200 };
  const results = await Promise.allSettled([store.reserveRequest(claim, 1, estimate), store.reserveRequest(claim, 2, estimate)]);
  assert.equal(results.filter(({ status }) => status === 'fulfilled').length, 1);
  const ordinal = results.findIndex(({ status }) => status === 'fulfilled') + 1;
  await assert.rejects(store.reserveRequest(claim, ordinal, { input: 1, outputLimit: 1 }), { code: '23505' });
  await assert.rejects(store.settleRequest(claim, ordinal, usage), /cannot be settled/);
  await store.settleRequest(claim, ordinal, { ...usage, input: 9000 });
  await assert.rejects(store.settleRequest(claim, ordinal, { ...usage, input: 9000 }), /cannot be settled/);
  await assert.rejects(pool.query('UPDATE stage2_requests SET charged_cost = 0 WHERE run_id = $1', [id]), { code: '42501' });
});

test('expired fixture dispatch retains the reservation, rejects stale usage, and escalates without replay', async () => {
  const { id } = await start();
  const claim = await claimPm(id);
  await store.reserveRequest(claim, 1, { input: 60, outputLimit: 40 });
  await pool.query("UPDATE runs SET lease_until = clock_timestamp() - interval '1 second' WHERE id = $1", [id]);
  assert.equal((await store.claim(randomUUID(), id)).kind, 'progress');
  await assert.rejects(store.settleRequest(claim, 1, usage), /no longer authorized/);
  assert.equal(await store.finish(claim, { kind: 'blocked', reason: 'stale' }, zero), false);
  const status = await store.status(id);
  assert.equal(status.state.kind, 'escalated');
  if (status.state.kind !== 'escalated') throw new Error('Expected escalation.');
  assert.equal(status.state.retryNode, null);
  assert.equal(status.state.reason, 'fixture_usage_unresolved');
  assert.deepEqual(status.fixtureUsage, { tokens: 100, cost: 440, measuredTokens: 0, pricedCost: 0, unknown: 1, settled: 0 });
  assert.equal((await store.claim(randomUUID(), id)).kind, 'idle');
});

test('expired fixture attempt without a dispatch can retry safely', async () => {
  const { id } = await start();
  const claim = await claimPm(id);
  await pool.query("UPDATE runs SET lease_until = clock_timestamp() - interval '1 second' WHERE id = $1", [id]);
  assert.equal((await store.claim(randomUUID(), id)).kind, 'progress');
  await pool.query('UPDATE runs SET available_at = clock_timestamp() WHERE id = $1', [id]);
  const next = await store.claim(randomUUID(), id);
  if (next.kind !== 'claim') throw new Error('Expected a replacement attempt.');
  assert.equal(next.claim.epoch, claim.epoch + 1);
  await assert.rejects(store.reserveRequest(claim, 1, { input: 60, outputLimit: 40 }), /no longer authorized/);
});

test('recovery records an abandoned attempt older than the 32-bit millisecond limit', async () => {
  const { id } = await start();
  const worker = randomUUID();
  const db = await pool.connect();
  try {
    await db.query('BEGIN');
    // Seed the historical claim without changing an immutable attempt timestamp.
    await db.query(`UPDATE runs SET lease_owner = $2, lease_epoch = 1,
      lease_until = clock_timestamp() + interval '45 seconds' WHERE id = $1`, [id, worker]);
    await db.query('UPDATE run_budgets SET attempts_used = 1, time_reserved_ms = 30000 WHERE run_id = $1', [id]);
    await db.query(`INSERT INTO run_attempts (run_id, attempt_number, state_version, lease_epoch, node, status,
      reserved_tokens, reserved_cost, reserved_time_ms, started_at)
      VALUES ($1, 1, 0, 1, 'INTAKE', 'running', 0, 0, 30000, clock_timestamp() - interval '720 hours')`, [id]);
    await db.query('SELECT stage2_register_lease($1, 1, $2, 1, 0)', [id, worker]);
    await db.query("UPDATE runs SET lease_until = clock_timestamp() - interval '1 second' WHERE id = $1", [id]);
    await db.query('COMMIT');
  } finally {
    await db.query('ROLLBACK');
    db.release();
  }

  assert.equal((await store.claim(randomUUID(), id)).kind, 'progress');
  const events = await store.events(id, 0);
  const recovery = events.find(({ type }) => type === 'lease_recovered');
  assert.ok(Number.isSafeInteger(recovery?.details.observedElapsedMs));
  assert.ok(recovery.details.observedElapsedMs >= 2_592_000_000);
  assert.equal(recovery.details.charged.timeMs, 30_000);
  assert.ok(events.some(({ type }) => type === 'retry_scheduled'));
  const result = await pool.query('SELECT status, charged_time_ms FROM run_attempts WHERE run_id = $1', [id]);
  assert.deepEqual(result.rows, [{ status: 'abandoned', charged_time_ms: 30_000 }]);
  assert.equal((await store.status(id)).budget.time_reserved_ms, 0);
});

test('changed issue scope is blocked before any provider reservation and snapshots have no update grant', async () => {
  const { id } = await start();
  await tick(id);
  await tick(id, { verifyIssue: async () => false });
  const status = await store.status(id);
  assert.equal(status.fixtureUsage?.tokens, 0);
  if (status.state.kind !== 'escalated') throw new Error('Expected escalation.');
  assert.equal(status.state.reason, 'issue_snapshot_changed');
  await assert.rejects(pool.query('UPDATE stage2_runs SET base_sha = $2 WHERE run_id = $1', [id, '0'.repeat(40)]), { code: '42501' });
  await assert.rejects(pool.query('UPDATE runs SET policy_version = 1 WHERE id = $1', [id]), { code: '42501' });
});

test('a QA verdict alone cannot complete a fixture candidate', async () => {
  const { id } = await start();
  for (let step = 0; step < 4; step++) await tick(id);
  const work = await store.claim(randomUUID(), id);
  if (work.kind !== 'claim' || !work.claim.state.context.candidateId) throw new Error('Expected a QA candidate.');
  assert.equal(work.claim.state.node, 'QA_SECURITY');
  await store.finish(work.claim, { kind: 'qa_pass', candidateId: work.claim.state.context.candidateId }, zero);
  const state = (await store.status(id)).state;
  if (state.kind !== 'escalated') throw new Error('Expected escalation.');
  assert.equal(state.reason, 'missing_candidate_verification');
});

test('an expired reservation cannot be settled by raw runtime-role SQL or gain a settlement audit', async () => {
  const { id } = await start();
  const claim = await claimPm(id);
  await store.reserveRequest(claim, 1, { input: 60, outputLimit: 40 });
  await pool.query("UPDATE runs SET lease_until = clock_timestamp() - interval '1 second' WHERE id = $1", [id]);
  await assert.rejects(pool.query(`UPDATE stage2_requests SET status = 'settled', cached_tokens = 10,
    output_tokens = 20, reasoning_tokens = 5, charged_cost = 270 WHERE run_id = $1`, [id]), { code: '42501' });
  await assert.rejects(store.settleRequest(claim, 1, usage), { code: '42501' });
  await assert.rejects(pool.query("UPDATE runs SET lease_until = clock_timestamp() + interval '30 seconds' WHERE id = $1", [id]),
    { code: '23514' });
  const result = await pool.query('SELECT status FROM stage2_requests WHERE run_id = $1', [id]);
  assert.equal(result.rows[0].status, 'in_flight');
  assert.ok(!(await store.events(id, 0)).some(({ type }) => type === 'fixture_request_settled'));
});

test('settlement requires the private capability and matching owner and epoch, and PostgreSQL writes the audit', async () => {
  const { id } = await start();
  const claim = await claimPm(id);
  await store.reserveRequest(claim, 1, { input: 60, outputLimit: 40 });
  await assert.rejects(pool.query('SELECT capability FROM stage2_leases WHERE run_id = $1', [id]), { code: '42501' });
  await assert.rejects(store.settleRequest({ ...claim, leaseCapability: randomUUID() }, 1, usage), { code: '42501' });
  await assert.rejects(store.settleRequest({ ...claim, worker: randomUUID() }, 1, usage), { code: '42501' });
  await assert.rejects(store.settleRequest({ ...claim, epoch: claim.epoch + 1 }, 1, usage), { code: '42501' });
  await assert.rejects(pool.query(`INSERT INTO run_events (run_id, sequence, state_version, type, actor, details)
    VALUES ($1, 999, $2, 'fixture_request_settled', $3, '{}')`, [id, claim.version, claim.worker]), { code: '42501' });
  await store.settleRequest(claim, 1, usage);
  const audit = (await store.events(id, 0)).filter(({ type }) => type === 'fixture_request_settled');
  assert.equal(audit.length, 1);
  assert.equal(audit[0].actor, claim.worker);
  assert.equal(audit[0].details.epoch, claim.epoch);
  assert.equal(audit[0].details.attempt, claim.attemptNumber);
  assert.equal(audit[0].details.cost, 270);
});

test('settlement rechecks expiry after waiting for the run lock and writes no usage or audit', async () => {
  const { id } = await start();
  await tick(id);
  const shortStore = new Store(pool, 'fixture', 500);
  const work = await shortStore.claim(randomUUID(), id);
  if (work.kind !== 'claim') throw new Error('Expected a fixture claim.');
  const { claim } = work;
  await shortStore.reserveRequest(claim, 1, { input: 60, outputLimit: 40 });
  const locker = await pool.connect();
  try {
    await locker.query('BEGIN');
    await locker.query('SELECT id FROM runs WHERE id = $1 FOR UPDATE', [id]);
    const rejection = assert.rejects(shortStore.settleRequest(claim, 1, usage), { code: '42501' });
    await delay(650);
    await locker.query('ROLLBACK');
    await rejection;
  } finally {
    await locker.query('ROLLBACK');
    locker.release();
  }
  assert.equal((await pool.query('SELECT status FROM stage2_requests WHERE run_id = $1', [id])).rows[0].status, 'in_flight');
  assert.ok(!(await store.events(id, 0)).some(({ type }) => type === 'fixture_request_settled'));
});

test('a fixture result returned after settlement crosses the step deadline reports full elapsed time', async (t) => {
  const { id } = await start();
  await tick(id);
  const claim = store.claim.bind(store);
  t.mock.method(store, 'claim', async (worker: string, runId: string) => {
    const work = await claim(worker, runId);
    if (work.kind === 'claim') work.claim.reservation.timeMs = 150;
    return work;
  });
  const settle = store.settleRequest.bind(store);
  t.mock.method(store, 'settleRequest', async (...args: Parameters<typeof settle>) => {
    await settle(...args);
    await delay(250);
  });
  await tick(id);
  const final = await store.status(id);
  assert.equal(final.state.kind, 'escalated');
  if (final.state.kind !== 'escalated') throw new Error('Expected timeout escalation.');
  assert.equal(final.state.reason, 'fixture_timeout');
  assert.equal(final.fixtureUsage?.settled, 1);
  const event = (await store.events(id, 0)).findLast(({ type }) => type === 'attempt_finished');
  assert.ok(event?.details.observedElapsedMs >= 250);
});

test('finalization that crosses the database deadline rolls back success and reports charged and observed time', async () => {
  const { id } = await start();
  await tick(id);
  const shortStore = new Store(pool, 'fixture', 500);
  const work = await shortStore.claim(randomUUID(), id);
  if (work.kind !== 'claim') throw new Error('Expected a fixture claim.');
  const locker = await pool.connect();
  try {
    await locker.query('BEGIN');
    await locker.query('SELECT run_id FROM run_budgets WHERE run_id = $1 FOR UPDATE', [id]);
    const finished = shortStore.finish(work.claim, { kind: 'pm', scope: 'Fixture', criteria: ['Verified'] }, zero);
    await delay(650);
    await locker.query('ROLLBACK');
    assert.equal(await finished, true);
  } finally {
    await locker.query('ROLLBACK');
    locker.release();
  }
  const state = (await store.status(id)).state;
  assert.deepEqual(state, { kind: 'escalated', reason: 'fixture_timeout', retryNode: null, context: {} });
  const events = await store.events(id, 0);
  assert.ok(!events.some(({ details }) => details.to === 'ARCHITECT'));
  const event = events.findLast(({ type }) => type === 'attempt_finished');
  assert.ok(event?.details.observedElapsedMs >= 650);
  assert.equal(event.details.chargedTimeMs, 500);
});

test('blocked finalization that crosses the execution deadline rolls back and records one timeout', async () => {
  const { id } = await start();
  await tick(id);
  const attemptMs = 1500;
  const shortStore = new Store(pool, 'fixture', attemptMs);
  const before = await store.status(id);
  const work = await shortStore.claim(randomUUID(), id);
  if (work.kind !== 'claim') throw new Error('Expected a fixture claim.');
  const { rows: [attempt] } = await pool.query<{ deadline: string }>(`
    SELECT (started_at + reserved_time_ms * interval '1 millisecond')::text AS deadline
    FROM run_attempts WHERE run_id = $1 AND attempt_number = $2`, [id, work.claim.attemptNumber]);
  assert.ok(attempt);
  const locker = await pool.connect();
  let finished: Promise<boolean> | undefined;
  try {
    await locker.query('BEGIN');
    const { rows: [backend] } = await locker.query<{ pid: number }>('SELECT pg_backend_pid() AS pid');
    assert.ok(backend);
    await locker.query('SELECT run_id FROM run_budgets WHERE run_id = $1 FOR UPDATE', [id]);
    finished = shortStore.finish(work.claim, { kind: 'blocked', reason: 'fixture_adapter_error' }, zero);

    for (;;) {
      const result: QueryResult<{ waiting: boolean; expired: boolean }> = await pool.query(`
        SELECT EXISTS (SELECT 1 FROM pg_stat_activity WHERE $1 = ANY(pg_blocking_pids(pid))) AS waiting,
               clock_timestamp() >= $2::timestamptz AS expired`, [backend.pid, attempt.deadline]);
      const activity = result.rows[0];
      assert.ok(activity);
      assert.equal(activity.expired, false, 'Finalization must reach the budget lock before the execution deadline.');
      if (activity.waiting) break;
      await delay(10);
    }
    await locker.query('SELECT pg_sleep_until($1::timestamptz)', [attempt.deadline]);
    const { rows: [lease] } = await locker.query<{ valid: boolean }>(
      'SELECT lease_until > clock_timestamp() AS valid FROM runs WHERE id = $1', [id]);
    assert.equal(lease?.valid, true);
  } finally {
    await locker.query('ROLLBACK');
    locker.release();
  }

  assert.equal(await finished, true);
  const status = await store.status(id);
  assert.deepEqual(status.state, { kind: 'escalated', reason: 'fixture_timeout', retryNode: null, context: {} });
  assert.equal(status.state_version, before.state_version + 1);
  assert.equal(status.budget.time_reserved_ms, before.budget.time_reserved_ms);
  assert.equal(status.budget.time_charged_ms, before.budget.time_charged_ms + attemptMs);
  const events = await store.events(id, 0);
  assert.deepEqual(events.filter(({ type }) => type === 'escalated').map(({ details }) => details.reason), ['fixture_timeout']);
  const finishedEvents = events.filter(({ type }) => type === 'attempt_finished');
  assert.equal(finishedEvents.length, 2, 'Expected one finish each for Intake and PM.');
  const event = finishedEvents.at(-1);
  assert.ok(event?.details.observedElapsedMs >= attemptMs);
  assert.equal(event.details.chargedTimeMs, attemptMs);
});

test('blocked finalization within the execution deadline keeps its reason', async () => {
  const { id } = await start();
  const claim = await claimPm(id);
  assert.equal(await store.finish(claim, { kind: 'blocked', reason: 'fixture_adapter_error' }, zero), true);
  assert.deepEqual((await store.status(id)).state,
    { kind: 'escalated', reason: 'fixture_adapter_error', retryNode: null, context: {} });
});

test('lease expiry during blocked finalization rolls back and leaves the attempt to recovery', async () => {
  const { id } = await start();
  const claim = await claimPm(id);
  await store.reserveRequest(claim, 1, { input: 60, outputLimit: 40 });
  const locker = await pool.connect();
  let finished: Promise<boolean> | undefined;
  try {
    const { rows: [lease] } = await pool.query<{ leaseUntil: string }>(`
      UPDATE runs SET lease_until = clock_timestamp() + interval '3 seconds'
      WHERE id = $1 RETURNING lease_until::text AS "leaseUntil"`, [id]);
    assert.ok(lease, 'Expected the fixture run to have a shortened lease.');
    await locker.query('BEGIN');
    const { rows: [backend] } = await locker.query<{ pid: number }>('SELECT pg_backend_pid() AS pid');
    assert.ok(backend, 'Expected the lock holder to have a backend PID.');
    await locker.query('SELECT run_id FROM run_budgets WHERE run_id = $1 FOR UPDATE', [id]);
    finished = store.finish(claim, { kind: 'blocked', reason: 'fixture_adapter_error' }, zero);

    // Observe finalization waiting for the budget row before letting its lease expire.
    type LeaseWaitStatus = { waiting: boolean; expired: boolean };
    for (;;) {
      const activityResult: QueryResult<LeaseWaitStatus> = await pool.query<LeaseWaitStatus>(`
        SELECT EXISTS (SELECT 1 FROM pg_stat_activity WHERE $1 = ANY(pg_blocking_pids(pid))) AS waiting,
               clock_timestamp() >= $2::timestamptz AS expired`, [backend.pid, lease.leaseUntil]);
      const activity: LeaseWaitStatus | undefined = activityResult.rows[0];
      assert.ok(activity, 'Expected a lock and lease status row from PostgreSQL.');
      assert.equal(activity.expired, false, 'Finalization must reach the row lock before its lease expires.');
      if (activity.waiting) break;
      await delay(10);
    }
    await locker.query('SELECT pg_sleep_until($1::timestamptz)', [lease.leaseUntil]);
  } finally {
    await locker.query('ROLLBACK');
    locker.release();
  }

  assert.equal(await finished, false);
  const pending = await store.status(id);
  assert.equal(pending.state.kind, 'runnable');
  assert.equal(pending.state_version, claim.version);
  assert.equal(pending.lease_owner, claim.worker);
  assert.equal(pending.fixtureUsage?.unknown, 0);
  const pendingEvents = await store.events(id, 0);
  assert.ok(!pendingEvents.some(({ type, details }) => type === 'fixture_requests_quarantined'
    || (type === 'attempt_finished' && details.attempt === claim.attemptNumber)));
  const { rows: [pendingAttempt] } = await pool.query<{ status: string }>(
    'SELECT status FROM run_attempts WHERE run_id = $1 AND attempt_number = $2', [id, claim.attemptNumber]);
  assert.ok(pendingAttempt, 'Expected the attempt to remain available for recovery.');
  assert.equal(pendingAttempt.status, 'running');

  assert.deepEqual(await store.claim(randomUUID(), id), { kind: 'progress' });
  const recovered = await store.status(id);
  assert.deepEqual(recovered.state, { kind: 'escalated', reason: 'fixture_usage_unresolved', retryNode: null, context: {} });
  assert.equal(recovered.fixtureUsage?.unknown, 1);
  const recoveryEvents = await store.events(id, 0);
  assert.ok(recoveryEvents.some(({ type, details }) => type === 'lease_recovered' && details.attempt === claim.attemptNumber));
  const { rows: [recoveredAttempt] } = await pool.query<{ status: string }>(
    'SELECT status FROM run_attempts WHERE run_id = $1 AND attempt_number = $2', [id, claim.attemptNumber]);
  assert.ok(recoveredAttempt, 'Expected recovery to retain the attempt record.');
  assert.equal(recoveredAttempt.status, 'abandoned');
});

for (const { description, reason, dispatch } of [
  { description: 'a blocked outcome with an in-flight request', reason: 'fixture_adapter_error', dispatch: true },
  { description: 'a timeout outcome without a dispatch', reason: 'fixture_timeout', dispatch: false },
]) {
  test(`lease expiry before COMMIT rejects ${description} and leaves recovery in charge`, async (t) => {
    const { id } = await start();
    const claim = await claimPm(id);
    if (dispatch) await store.reserveRequest(claim, 1, { input: 60, outputLimit: 40 });
    const before = await store.status(id);
    const beforeEvents = await store.events(id, 0);

    const commitPool = localPool(url);
    t.after(() => commitPool.end());
    const client = await commitPool.connect();
    const query = client.query.bind(client);
    let signalCommit!: () => void;
    const atCommit = new Promise<void>((resolve) => { signalCommit = resolve; });
    let releaseCommit!: () => void;
    const commitReleased = new Promise<void>((resolve) => { releaseCommit = resolve; });
    t.mock.method(client, 'query', async (sql: string, values?: unknown[]) => {
      if (sql === 'COMMIT') {
        signalCommit();
        await commitReleased;
      }
      return values === undefined ? query(sql) : query(sql, values);
    });
    client.release();

    const { rows: [lease] } = await pool.query<{ deadline: string }>(`
      UPDATE runs SET lease_until = clock_timestamp() + interval '3 seconds'
      WHERE id = $1 RETURNING lease_until::text AS deadline`, [id]);
    assert.ok(lease);
    const finalizingStore = new Store(commitPool, 'fixture');
    const finished = finalizingStore.finish(claim, { kind: 'blocked', reason }, zero);
    try {
      await Promise.race([atCommit, finished.then(() => assert.fail('Finalization did not reach COMMIT.'))]);
      const { rows: [clock] } = await pool.query<{ valid: boolean }>(
        'SELECT clock_timestamp() < $1::timestamptz AS valid', [lease.deadline]);
      assert.equal(clock?.valid, true, 'The lease must still be valid when COMMIT is intercepted.');
      await pool.query('SELECT pg_sleep_until($1::timestamptz)', [lease.deadline]);
    } finally {
      releaseCommit();
      // Drain the promise on a harness failure too, before closing the pool.
      await finished.catch(() => {});
    }

    assert.equal(await finished, false, 'Expiry before COMMIT must reject the proposed outcome.');
    assert.deepEqual(await store.status(id), before);
    assert.deepEqual(await store.events(id, 0), beforeEvents);
    const { rows: [pendingAttempt] } = await pool.query(
      'SELECT status, outcome, charged_time_ms FROM run_attempts WHERE run_id = $1 AND attempt_number = $2',
      [id, claim.attemptNumber]);
    assert.deepEqual(pendingAttempt, { status: 'running', outcome: null, charged_time_ms: null });
    const { rows: [checkpoint] } = await pool.query(
      'SELECT count(*)::int AS count FROM run_checkpoints WHERE run_id = $1 AND state_version > $2', [id, claim.version]);
    assert.equal(checkpoint?.count, 0);
    const { rows: [pendingLease] } = await pool.query(
      'SELECT lease_until::text AS deadline, lease_epoch AS epoch FROM runs WHERE id = $1', [id]);
    assert.deepEqual(pendingLease, { deadline: lease.deadline, epoch: claim.epoch });
    const requestState = () => pool.query<{ status: string }>(
      'SELECT status FROM stage2_requests WHERE run_id = $1 AND attempt_number = $2', [id, claim.attemptNumber]);
    assert.deepEqual((await requestState()).rows, dispatch ? [{ status: 'in_flight' }] : []);

    assert.deepEqual(await store.claim(randomUUID(), id), { kind: 'progress' });
    const recovered = await store.status(id);
    assert.equal(recovered.budget.time_reserved_ms, before.budget.time_reserved_ms - claim.reservation.timeMs);
    assert.equal(recovered.budget.time_charged_ms, before.budget.time_charged_ms + claim.reservation.timeMs);
    const { rows: [recoveredAttempt] } = await pool.query(
      'SELECT status, outcome, charged_time_ms FROM run_attempts WHERE run_id = $1 AND attempt_number = $2',
      [id, claim.attemptNumber]);
    assert.deepEqual(recoveredAttempt, { status: 'abandoned', outcome: 'lease_expired', charged_time_ms: claim.reservation.timeMs });
    const recoveryEvents = await store.events(id, beforeEvents.at(-1).sequence);
    assert.deepEqual(recoveryEvents.map(({ type }) => type), dispatch
      ? ['lease_recovered', 'fixture_requests_quarantined', 'escalated'] : ['lease_recovered', 'retry_scheduled']);
    if (dispatch) {
      assert.deepEqual((await requestState()).rows, [{ status: 'unknown' }]);
      assert.equal(recovered.fixtureUsage?.tokens, before.fixtureUsage?.tokens);
      assert.equal(recovered.fixtureUsage?.cost, before.fixtureUsage?.cost);
      assert.deepEqual(recovered.state,
        { kind: 'escalated', reason: 'fixture_usage_unresolved', retryNode: null, context: {} });
      assert.deepEqual(await store.claim(randomUUID(), id), { kind: 'idle' });
    } else {
      assert.deepEqual(recovered.state, before.state);
      assert.equal(recovered.state_version, claim.version);
    }
    assert.equal(await store.finish(claim, { kind: 'blocked', reason }, zero), false);
  });
}
