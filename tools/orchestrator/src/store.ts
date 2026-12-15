import { createHash, randomUUID } from 'node:crypto';
import { DatabaseError, Pool, type PoolClient } from 'pg';
import { closed, escalate, parseState, runnable, stateName, transition, type Node, type Outcome, type State } from './graph.js';
import { reserveFor, usageMode, type MockInput, type Usage } from './mock-agents.js';
import {
  answerSchema, isPostgresText, policy, reasonSchema, requestDigest, requestSchema, scenarioSchema,
  type Answer, type Request, type Scenario,
} from './request.js';
import { checkId, estimateSchema, executionSchema, fixtureCost, fixtureCostLimit, fixtureEstimate, usageSchema, type Execution, type ProviderUsage } from './stage2/contracts.js';

export class WorkflowError extends Error {}
export class FixtureBudgetError extends WorkflowError {}
class FixtureFinalizeDeadline extends Error {}
class FixtureLeaseExpired extends Error {}

function isFixtureLeaseExpired(error: unknown): boolean {
  return error instanceof FixtureLeaseExpired || (error instanceof DatabaseError && error.code === 'PZ201');
}

interface Run {
  id: string;
  request: unknown;
  request_digest: string;
  scenario: string;
  graph_version: number;
  policy_version: number;
  state_version: number;
  state: string;
  wait_until: Date | null;
  wait_expired: boolean;
  clarification_rounds: number;
  lease_epoch: number;
  lease_owner: string | null;
}

const lockedRun = 'SELECT *, wait_until <= clock_timestamp() AS wait_expired FROM runs';
const supported = 'graph_version = 1 AND policy_version = $2';

interface Budget {
  attempt_limit: number;
  repair_limit: number;
  token_limit: number;
  cost_limit: number;
  time_limit_ms: number;
  attempts_used: number;
  repairs_used: number;
  tokens_charged: number;
  tokens_reserved: number;
  cost_charged: number;
  cost_reserved: number;
  time_charged_ms: number;
  time_reserved_ms: number;
}

interface Attempt {
  attempt_number: number;
  lease_epoch: number;
  reserved_tokens: number;
  reserved_cost: number;
  reserved_time_ms: number;
}

export interface Claim extends MockInput {
  id: string;
  version: number;
  epoch: number;
  worker: string;
  attemptNumber: number;
  reservation: Usage;
  execution?: Execution;
  leaseCapability?: string;
}

export interface CandidateEvidence {
  candidateId: string;
  checks: { id: string; passed: boolean; timeMs: number }[];
}

type Work = { kind: 'idle' } | { kind: 'progress' } | { kind: 'claim'; claim: Claim };
type Resume = { kind: 'answer'; questionId: string; answer: Answer } | { kind: 'retry' | 'close'; reason: string };

function requireRow<T>(rows: T[]): T {
  const row = rows[0];
  if (!row) throw new Error('Missing workflow database row');
  return row;
}

function fits(budget: Budget, reservation: Usage) {
  return budget.attempts_used < budget.attempt_limit
    && budget.tokens_charged + budget.tokens_reserved + reservation.tokens <= budget.token_limit
    && budget.cost_charged + budget.cost_reserved + reservation.cost <= budget.cost_limit
    && budget.time_charged_ms + budget.time_reserved_ms + reservation.timeMs <= budget.time_limit_ms;
}

function validatePersistenceText(value: unknown): void {
  if (typeof value === 'string') {
    if (!isPostgresText(value)) throw new WorkflowError('Invalid PostgreSQL text.');
  } else if (value && typeof value === 'object') {
    for (const entry of Object.values(value)) validatePersistenceText(entry);
  }
}

export function localPool(urlValue: string | undefined) {
  let url: URL;
  try {
    url = new URL(urlValue ?? '');
  } catch {
    throw new WorkflowError('Set ORCHESTRATOR_DATABASE_URL to the local runtime database URL.');
  }
  const roles = new Map([['/kezekai_orchestrator', 'orchestrator_runtime'],
    ['/kezekai_orchestrator_test', 'orchestrator_test_runtime']]);
  if (url.protocol !== 'postgresql:' || url.hostname !== '127.0.0.1' || url.port !== '55439'
    || url.username !== roles.get(url.pathname) || !url.password || url.search || url.hash) {
    throw new WorkflowError('Use loopback PostgreSQL on port 55439 and the runtime identity assigned to the Stage 1 database.');
  }
  return new Pool({ connectionString: urlValue, ssl: false, connectionTimeoutMillis: 5_000,
    statement_timeout: 10_000, application_name: 'kezekai-stage1' });
}

export class Store {
  constructor(private readonly pool: Pool, private readonly mode: 'stage1' | 'fixture' = 'stage1',
    private readonly fixtureAttemptMs: number = policy.attemptMs) {
    if (!Number.isInteger(fixtureAttemptMs) || fixtureAttemptMs < 1 || fixtureAttemptMs > policy.attemptMs) {
      throw new WorkflowError('Invalid fixture attempt time limit.');
    }
  }

  private async transaction<T>(work: (db: PoolClient) => Promise<T>) {
    const db = await this.pool.connect();
    try {
      await db.query('BEGIN');
      const result = await work(db);
      await db.query('COMMIT');
      return result;
    } catch (error) {
      await db.query('ROLLBACK');
      throw error;
    } finally {
      db.release();
    }
  }

  private async run(db: PoolClient, id: string) {
    const { rows } = await db.query<Run>(lockedRun + ' WHERE id = $1 FOR UPDATE', [id]);
    const run = rows[0];
    if (!run) throw new WorkflowError('Run not found.');
    if (run.graph_version !== 1 || ![1, 2].includes(run.policy_version)) throw new WorkflowError('Unsupported run version.');
    return run;
  }

  private async budget(db: PoolClient, id: string) {
    return requireRow((await db.query<Budget>('SELECT * FROM run_budgets WHERE run_id = $1', [id])).rows);
  }

  private async state(db: PoolClient, run: Run) {
    const { rows } = await db.query<{ payload: unknown; schema_version: number; state: string }>(
      'SELECT payload, schema_version, state FROM run_checkpoints WHERE run_id = $1 AND state_version = $2',
      [run.id, run.state_version],
    );
    const checkpoint = requireRow(rows);
    if (checkpoint.schema_version !== 1) throw new WorkflowError('Unsupported checkpoint version.');
    const state = parseState(checkpoint.payload);
    if (stateName(state) !== run.state || checkpoint.state !== run.state) throw new Error('Inconsistent checkpoint state');
    return state;
  }

  private async event(db: PoolClient, id: string, type: string, actor: string, details: object = {}) {
    validatePersistenceText([actor, details]);
    const { rows } = await db.query<{ event_sequence: number; state_version: number }>(
      `UPDATE runs SET event_sequence = event_sequence + 1, updated_at = clock_timestamp()
       WHERE id = $1 RETURNING event_sequence, state_version`, [id],
    );
    const { event_sequence, state_version } = requireRow(rows);
    await db.query(
      `INSERT INTO run_events (run_id, sequence, state_version, type, actor, details)
       VALUES ($1, $2, $3, $4, $5, $6)`,
      [id, event_sequence, state_version, type, actor, details],
    );
  }

  private async checkpoint(db: PoolClient, id: string, version: number, state: State, completedNode?: Node, evidence: object = {}) {
    validatePersistenceText([state, evidence]);
    const candidate = 'context' in state ? state.context.candidateId : undefined;
    await db.query(
      `INSERT INTO run_checkpoints (run_id, state_version, state, completed_node, candidate_id, payload, evidence)
       VALUES ($1, $2, $3, $4, $5, $6, $7)`, [id, version, stateName(state), completedNode, candidate, state, evidence],
    );
  }

  private async advance(db: PoolClient, run: Run, next: State, actor: string, type: string, details: object, node?: Node) {
    if (next.kind === 'escalated') next = await this.permittedEscalation(db, run, next, await this.budget(db, run.id));
    const name = stateName(next);
    await db.query(
      `UPDATE runs SET state = $2, state_version = state_version + 1, available_at = clock_timestamp(),
        wait_until = CASE WHEN $3 THEN clock_timestamp() + $4::int * interval '1 hour' END,
        clarification_rounds = clarification_rounds + CASE WHEN $3 THEN 1 ELSE 0 END,
        lease_owner = NULL, lease_until = NULL WHERE id = $1`,
      [run.id, name, next.kind === 'clarification', policy.clarificationHours],
    );
    await this.checkpoint(db, run.id, run.state_version + 1, next, node, details);
    const stateDetails = next.kind === 'clarification' ? { questionId: next.questionId, fields: next.fields }
      : next.kind === 'escalated' || next.kind === 'closed' ? { reason: next.reason } : {};
    await this.event(db, run.id, type, actor, { from: run.state, to: name, ...stateDetails, ...details });
  }

  async start(input: Request, scenario: Scenario, actor: string, metadata?: Execution) {
    const request = requestSchema.parse(input);
    if (request.repository !== policy.repository.toLowerCase() || !request.labels.includes(policy.requiredLabel)) {
      throw new WorkflowError('Request must use the configured repository and orchestrator issue label.');
    }
    const execution = metadata === undefined ? undefined : executionSchema.parse(metadata);
    if ((this.mode === 'fixture') !== Boolean(execution) || (execution && (
        scenario !== 'happy' || execution.issue.number !== request.issueNumber || request.classification !== 'engineering'))) {
      throw new WorkflowError('Invalid execution mode or issue snapshot.');
    }
    const digest = execution ? createHash('sha256').update(JSON.stringify({ request, execution })).digest('hex')
      : requestDigest(request, scenario);
    return this.transaction(async (db) => {
      const existing = async () => (await db.query<Pick<Run, 'id' | 'request_digest'>>(
        'SELECT id, request_digest FROM runs WHERE repository = $1 AND idempotency_key = $2',
        [request.repository, request.idempotencyKey],
      )).rows[0];
      const replay = (prior: Pick<Run, 'id' | 'request_digest'>) => {
        if (prior.request_digest !== digest) throw new WorkflowError('Idempotency key is already bound to another submission.');
        return { id: prior.id, duplicate: true };
      };
      const prior = await existing();
      if (prior) return replay(prior);
      if (request.duplicateOf) {
        const verified = await db.query('SELECT id FROM runs WHERE id = $1 AND repository = $2',
          [request.duplicateOf, request.repository]);
        if (!verified.rowCount) throw new WorkflowError('Canonical duplicate run is outside the configured repository or missing.');
      }
      const id = randomUUID();
      const inserted = await db.query(
        `INSERT INTO runs (id, repository, issue_number, idempotency_key, request_digest, request, scenario, state, policy_version)
         VALUES ($1, $2, $3, $4, $5, $6, $7, 'INTAKE', $8) ON CONFLICT DO NOTHING RETURNING id`,
        [id, request.repository, request.issueNumber, request.idempotencyKey, digest, request, scenario, execution ? 2 : 1],
      );
      if (!inserted.rowCount) {
        const raced = await existing();
        if (raced) return replay(raced);
        const open = (await db.query<{ id: string }>(
          `SELECT id FROM runs WHERE repository = $1 AND issue_number = $2 AND state NOT IN ('COMPLETED','CLOSED')`,
          [request.repository, request.issueNumber],
        )).rows[0];
        if (open) throw new WorkflowError('An open run already exists for this issue (' + open.id + ').');
        throw new WorkflowError('The issue run changed concurrently. Retry the submission.');
      }
      await db.query('INSERT INTO run_budgets (run_id) VALUES ($1)', [id]);
      if (execution) await db.query('INSERT INTO stage2_runs (run_id, issue_snapshot, base_sha) VALUES ($1, $2, $3)',
        [id, execution.issue, execution.baseSha]);
      await this.checkpoint(db, id, 0, runnable('INTAKE'));
      await this.event(db, id, 'submitted', actor, { source: 'local_operator', usageMode, scenario,
        ...(execution ? { executionMode: 'fixture', issue: execution.issue, baseSha: execution.baseSha } : {}) });
      return { id, duplicate: false };
    });
  }

  private async attempt(db: PoolClient, run: Run) {
    return requireRow((await db.query<Attempt>(
      `SELECT attempt_number, lease_epoch, reserved_tokens, reserved_cost, reserved_time_ms
       FROM run_attempts WHERE run_id = $1 AND lease_epoch = $2 AND status = 'running'`,
      [run.id, run.lease_epoch],
    )).rows);
  }

  private async settle(
    db: PoolClient, id: string, attempt: Attempt, charged: Usage, status: 'finished' | 'abandoned', outcome: string,
  ) {
    if (charged.tokens > attempt.reserved_tokens || charged.cost > attempt.reserved_cost
      || charged.timeMs > attempt.reserved_time_ms) throw new Error('Simulated usage exceeds reservation');
    await db.query(
      `UPDATE run_attempts SET status = $3, charged_tokens = $4, charged_cost = $5, charged_time_ms = $6,
        outcome = $7, finished_at = clock_timestamp() WHERE run_id = $1 AND attempt_number = $2`,
      [id, attempt.attempt_number, status, charged.tokens, charged.cost, charged.timeMs, outcome],
    );
    await db.query(
      `UPDATE run_budgets SET tokens_reserved = tokens_reserved - $2, cost_reserved = cost_reserved - $3,
       time_reserved_ms = time_reserved_ms - $4, tokens_charged = tokens_charged + $5,
       cost_charged = cost_charged + $6, time_charged_ms = time_charged_ms + $7 WHERE run_id = $1`,
      [id, attempt.reserved_tokens, attempt.reserved_cost, attempt.reserved_time_ms,
        charged.tokens, charged.cost, charged.timeMs],
    );
  }

  private async scheduleRetry(db: PoolClient, id: string, worker: string, reason: string) {
    await db.query(
      `UPDATE runs SET available_at = clock_timestamp() + $2::int * interval '1 millisecond',
       lease_owner = NULL, lease_until = NULL WHERE id = $1`, [id, policy.retryDelayMs],
    );
    await this.event(db, id, 'retry_scheduled', worker, { reason, delayMs: policy.retryDelayMs });
  }

  private async input(db: PoolClient, run: Run, state: Claim['state'], budget: Budget): Promise<MockInput> {
    const { rows } = await db.query<{ count: number }>(
      'SELECT count(*)::int AS count FROM run_attempts WHERE run_id = $1 AND state_version = $2', [run.id, run.state_version],
    );
    return { state, request: requestSchema.parse(run.request), scenario: scenarioSchema.parse(run.scenario),
      visitAttempt: requireRow(rows).count + 1, repairsUsed: budget.repairs_used, clarificationRounds: run.clarification_rounds };
  }

  private async permittedEscalation(db: PoolClient, run: Run, state: Extract<State, { kind: 'escalated' }>, budget: Budget) {
    if (!state.retryNode) return state;
    const reservation = this.reservation(run, { state: runnable(state.retryNode), scenario: scenarioSchema.parse(run.scenario) });
    if (fits(budget, reservation)) {
      if (run.policy_version === 2) {
        const usage = await this.fixtureUsage(db, run.id);
        if (usage.unknown > 0 || usage.tokens + fixtureEstimate.input + fixtureEstimate.outputLimit > budget.token_limit
          || usage.cost + fixtureCost(fixtureEstimate.input, 0, fixtureEstimate.outputLimit) > fixtureCostLimit) {
          return { ...state, retryNode: null };
        }
      }
      const retried = await db.query('SELECT 1 FROM run_events WHERE run_id = $1 AND type = $2 LIMIT 1', [run.id, 'operator_retry']);
      if (!retried.rowCount) return state;
    }
    return { ...state, retryNode: null };
  }

  private reservation(run: Run, input: Parameters<typeof reserveFor>[0]): Usage {
    return run.policy_version === 2 ? { tokens: 0, cost: 0, timeMs: this.fixtureAttemptMs } : reserveFor(input, policy.attemptMs);
  }

  private async execution(db: PoolClient, id: string) {
    const result = await db.query('SELECT base_sha AS "baseSha", issue_snapshot AS issue FROM stage2_runs WHERE run_id = $1', [id]);
    return executionSchema.parse(requireRow(result.rows));
  }

  private async fixtureUsage(db: PoolClient, id: string) {
    const result = await db.query<{ tokens: number; cost: number; measuredTokens: number; pricedCost: number; unknown: number; settled: number }>(
      `SELECT COALESCE(sum(input_tokens + COALESCE(output_tokens, output_limit)), 0)::int AS tokens,
        COALESCE(sum(COALESCE(charged_cost, reserved_cost)), 0)::int AS cost,
        COALESCE(sum(input_tokens + output_tokens), 0)::int AS "measuredTokens",
        COALESCE(sum(charged_cost), 0)::int AS "pricedCost",
        count(*) FILTER (WHERE status = 'unknown')::int AS unknown,
        count(*) FILTER (WHERE status = 'settled')::int AS settled
       FROM stage2_requests WHERE run_id = $1`, [id],
    );
    return requireRow(result.rows);
  }

  private async quarantineRequests(db: PoolClient, run: Run, capability?: string) {
    await db.query('SELECT stage2_quarantine_requests($1, $2, $3)', [run.id, run.lease_epoch, capability]);
    return (await this.fixtureUsage(db, run.id)).unknown > 0;
  }

  private async liveClaim(db: PoolClient, claim: Claim) {
    const run = await this.run(db, claim.id);
    const current = await db.query(`SELECT 1 FROM runs JOIN run_attempts ON run_attempts.run_id = runs.id
      WHERE runs.id = $1 AND lease_until > clock_timestamp()
        AND attempt_number = $2 AND run_attempts.lease_epoch = $3 AND status = 'running'`,
    [claim.id, claim.attemptNumber, claim.epoch]);
    if (!claim.execution || run.policy_version !== 2 || run.state_version !== claim.version
      || run.lease_epoch !== claim.epoch || run.lease_owner !== claim.worker || !current.rowCount) {
      throw new WorkflowError('Stage 2 attempt is no longer authorized.');
    }
    return run;
  }

  async reserveRequest(claim: Claim, ordinal: number, estimate: unknown) {
    const { input, outputLimit } = estimateSchema.parse(estimate);
    const cost = fixtureCost(input, 0, outputLimit);
    return this.transaction(async (db) => {
      const run = await this.liveClaim(db, claim);
      const budget = await this.budget(db, run.id);
      const usage = await this.fixtureUsage(db, run.id);
      if (usage.unknown > 0 || usage.tokens + input + outputLimit > budget.token_limit || usage.cost + cost > fixtureCostLimit) {
        throw new FixtureBudgetError('Stage 2 request exceeds the remaining budget.');
      }
      await db.query(`INSERT INTO stage2_requests (run_id, attempt_number, ordinal, input_tokens, output_limit, reserved_cost)
        VALUES ($1, $2, $3, $4, $5, $6)`, [run.id, claim.attemptNumber, ordinal, input, outputLimit, cost]);
      await this.event(db, run.id, 'fixture_request_reserved', claim.worker, { ordinal, input, outputLimit, cost, usageMode });
    });
  }

  async settleRequest(claim: Claim, ordinal: number, reported: ProviderUsage) {
    const usage = usageSchema.parse(reported);
    await this.pool.query('SELECT stage2_settle_request($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)',
      [claim.id, claim.attemptNumber, ordinal, claim.worker, claim.epoch, claim.version, claim.leaseCapability,
        usage.input, usage.cached, usage.output, usage.reasoning]);
  }

  private async observedFixtureTime(db: PoolClient, id: string, attempt: number) {
    const result = await db.query<{ elapsed: number }>(`SELECT ceil(greatest(0,
      extract(epoch FROM clock_timestamp() - started_at) * 1000))::double precision AS elapsed
      FROM run_attempts WHERE run_id = $1 AND attempt_number = $2`, [id, attempt]);
    return requireRow(result.rows).elapsed;
  }

  async claim(worker: string, runId?: string): Promise<Work> {
    const version = this.mode === 'fixture' ? 2 : 1;
    return this.transaction(async (db) => {
      const expired = (await db.query<Run>(
        lockedRun + ` WHERE ` + supported + ` AND state = 'WAITING_FOR_CLARIFICATION' AND wait_until <= clock_timestamp()
        AND ($1::uuid IS NULL OR id = $1) ORDER BY wait_until FOR UPDATE SKIP LOCKED LIMIT 1`, [runId, version],
      )).rows[0];
      if (expired) {
        await this.advance(db, expired, closed('clarification_expired'), worker, 'clarification_expired', {});
        return { kind: 'progress' };
      }
      const run = (await db.query<Run>(
        lockedRun + ` WHERE ` + supported + ` AND state IN ('INTAKE','PM','ARCHITECT','DEVELOPER','QA_SECURITY')
        AND available_at <= clock_timestamp() AND (lease_until IS NULL OR lease_until <= clock_timestamp())
        AND ($1::uuid IS NULL OR id = $1) ORDER BY available_at, created_at, id FOR UPDATE SKIP LOCKED LIMIT 1`, [runId, version],
      )).rows[0];
      if (!run) return { kind: 'idle' };
      const state = await this.state(db, run);
      if (state.kind !== 'runnable') throw new Error('Claimed checkpoint is not runnable');
      const budget = await this.budget(db, run.id);
      const input = await this.input(db, run, state, budget);
      const reservation = this.reservation(run, input);
      if (run.lease_owner) {
        const attempt = await this.attempt(db, run);
        const charged = { tokens: attempt.reserved_tokens, cost: attempt.reserved_cost, timeMs: attempt.reserved_time_ms };
        const observedElapsedMs = version === 2 ? await this.observedFixtureTime(db, run.id, attempt.attempt_number) : undefined;
        await this.settle(db, run.id, attempt, charged, 'abandoned', 'lease_expired');
        await this.event(db, run.id, 'lease_recovered', worker, { attempt: attempt.attempt_number, usageMode, charged,
          ...(observedElapsedMs === undefined ? {} : { observedElapsedMs, observation: 'recovery_time_since_claim' }) });
        if (version === 2 && await this.quarantineRequests(db, run)) {
          await this.advance(db, run, escalate(state, 'fixture_usage_unresolved'), worker, 'escalated', {});
          return { kind: 'progress' };
        }
        const canRetry = fits(await this.budget(db, run.id), reservation);
        if (input.visitAttempt === 2 && canRetry) {
          await this.scheduleRetry(db, run.id, worker, 'lease_expired');
        } else {
          await this.advance(db, run, escalate(state, canRetry ? 'recovery_retry_limit' : 'budget_exhausted', canRetry),
            worker, 'escalated', {});
        }
        return { kind: 'progress' };
      }
      if (!fits(budget, reservation)) {
        await this.advance(db, run, escalate(state, 'budget_exhausted'), worker, 'escalated', {});
        return { kind: 'progress' };
      }
      const epoch = run.lease_epoch + 1;
      const attemptNumber = budget.attempts_used + 1;
      await db.query(
        `UPDATE runs SET lease_owner = $2, lease_epoch = $3, lease_until = clock_timestamp() + $4::int * interval '1 millisecond'
         WHERE id = $1`, [run.id, worker, epoch, policy.leaseMs],
      );
      await db.query(
        `UPDATE run_budgets SET attempts_used = $2, tokens_reserved = tokens_reserved + $3,
         cost_reserved = cost_reserved + $4, time_reserved_ms = time_reserved_ms + $5 WHERE run_id = $1`,
        [run.id, attemptNumber, reservation.tokens, reservation.cost, reservation.timeMs],
      );
      await db.query(
        `INSERT INTO run_attempts (run_id, attempt_number, state_version, lease_epoch, node, status,
         reserved_tokens, reserved_cost, reserved_time_ms) VALUES ($1, $2, $3, $4, $5, 'running', $6, $7, $8)`,
        [run.id, attemptNumber, run.state_version, epoch, state.node, reservation.tokens, reservation.cost, reservation.timeMs],
      );
      await this.event(db, run.id, 'attempt_claimed', worker, { attempt: attemptNumber, node: state.node, usageMode, reservation });
      const leaseCapability = version === 2 ? requireRow((await db.query<{ capability: string }>(
        'SELECT stage2_register_lease($1, $2, $3, $4, $5) AS capability',
        [run.id, attemptNumber, worker, epoch, run.state_version],
      )).rows).capability : undefined;
      return { kind: 'claim', claim: { ...input, id: run.id, version: run.state_version, epoch, worker, reservation,
        attemptNumber, leaseCapability, execution: version === 2 ? await this.execution(db, run.id) : undefined } };
    });
  }

  async finish(claim: Claim, outcome: Outcome, usage: Usage, evidence?: CandidateEvidence) {
    validatePersistenceText(outcome);
    try {
      return await this.finishAttempt(claim, outcome, usage, evidence);
    } catch (error) {
      if (isFixtureLeaseExpired(error)) return false;
      if (!(error instanceof FixtureFinalizeDeadline)) throw error;
      try {
        return await this.finishAttempt(claim, { kind: 'blocked', reason: 'fixture_timeout' }, usage);
      } catch (error) {
        if (isFixtureLeaseExpired(error)) return false;
        throw error;
      }
    }
  }

  private async finishAttempt(claim: Claim, outcome: Outcome, usage: Usage, evidence?: CandidateEvidence) {
    return this.transaction(async (db) => {
      const { rows } = await db.query<Run>(
        lockedRun + ' WHERE id = $1 AND state_version = $2 AND lease_epoch = $3 AND lease_owner = $4 FOR UPDATE',
        [claim.id, claim.version, claim.epoch, claim.worker],
      );
      const run = rows[0];
      if (!run) return false;
      const lease = await db.query<{ lease_until: string }>(
        'SELECT lease_until::text AS lease_until FROM runs WHERE id = $1 AND lease_until > clock_timestamp()', [run.id]);
      if (!lease.rowCount) return false;
      const fixture = run.policy_version === 2;
      const attempt = await this.attempt(db, run);
      let observedElapsedMs = usage.timeMs;
      if (fixture) {
        observedElapsedMs = Math.max(observedElapsedMs, await this.observedFixtureTime(db, run.id, attempt.attempt_number));
        if (observedElapsedMs >= attempt.reserved_time_ms) {
          outcome = { kind: 'blocked', reason: 'fixture_timeout' };
          evidence = undefined;
        }
      }
      const handlingFixtureTimeout = outcome.kind === 'blocked' && outcome.reason === 'fixture_timeout';
      if (fixture && await this.quarantineRequests(db, run, claim.leaseCapability)) {
        outcome = { kind: 'blocked', reason: 'fixture_usage_unresolved' };
        evidence = undefined;
      }
      if (fixture && outcome.kind === 'qa_pass' &&
        (evidence?.candidateId !== outcome.candidateId || evidence.checks.length !== 1 ||
          evidence.checks[0]?.id !== checkId || evidence.checks[0]?.passed !== true)) {
        outcome = { kind: 'blocked', reason: 'missing_candidate_verification' };
        evidence = undefined;
      }
      const charged = fixture ? { ...usage, timeMs: Math.min(observedElapsedMs, attempt.reserved_time_ms) } : usage;
      await this.settle(db, run.id, attempt, charged, 'finished', outcome.kind);
      if (fixture) {
        observedElapsedMs = Math.max(observedElapsedMs, await this.observedFixtureTime(db, run.id, attempt.attempt_number));
        const chargedTime = Math.min(observedElapsedMs, attempt.reserved_time_ms);
        if (chargedTime > charged.timeMs) {
          await db.query('UPDATE run_attempts SET charged_time_ms = $3 WHERE run_id = $1 AND attempt_number = $2',
            [run.id, attempt.attempt_number, chargedTime]);
          await db.query('UPDATE run_budgets SET time_charged_ms = time_charged_ms + $2 WHERE run_id = $1',
            [run.id, chargedTime - charged.timeMs]);
          charged.timeMs = chargedTime;
        }
      }
      await this.event(db, run.id, 'attempt_finished', claim.worker, {
        attempt: attempt.attempt_number, outcome: outcome.kind, usageMode, usage: charged,
        ...(fixture ? { observedElapsedMs, chargedTimeMs: charged.timeMs } : {}),
      });
      const budget = await this.budget(db, run.id);
      if (outcome.kind === 'transient' && claim.visitAttempt === 1) {
        if (fits(budget, claim.reservation)) {
          await this.scheduleRetry(db, run.id, claim.worker, outcome.reason);
        } else {
          await this.advance(db, run, escalate(claim.state, 'budget_exhausted'), claim.worker, 'escalated', {});
        }
      } else {
        const next = transition(claim.state, outcome, { questionId: randomUUID(), rounds: run.clarification_rounds,
          repairAvailable: budget.repairs_used < budget.repair_limit, allowPmClarification: fixture });
        const repairing = outcome.kind === 'qa_repair' && next.kind === 'runnable' && next.node === 'DEVELOPER';
        if (repairing) await db.query('UPDATE run_budgets SET repairs_used = repairs_used + 1 WHERE run_id = $1', [run.id]);
        await this.advance(db, run, next, claim.worker,
          repairing ? 'qa_repair_scheduled' : next.kind === 'escalated' ? 'escalated' : 'transition',
          { outcome: outcome.kind, usageMode, ...(evidence ? { verification: evidence } : {}) }, claim.state.node);
      }
      if (fixture) {
        const result = await db.query<{ lease_expired: boolean; execution_expired: boolean }>(`
          SELECT $3::timestamptz <= checked_at AS lease_expired,
                 started_at + reserved_time_ms * interval '1 millisecond' <= checked_at AS execution_expired
          FROM run_attempts CROSS JOIN (SELECT clock_timestamp() AS checked_at) AS finalization
          WHERE run_id = $1 AND attempt_number = $2`, [run.id, attempt.attempt_number, requireRow(lease.rows).lease_until]);
        const deadlines = requireRow(result.rows);
        if (deadlines.lease_expired) throw new FixtureLeaseExpired();
        if (!handlingFixtureTimeout && deadlines.execution_expired) throw new FixtureFinalizeDeadline();
      }
      return true;
    });
  }

  async resume(id: string, version: number, decision: Resume, actor: string) {
    return this.transaction(async (db) => {
      const run = await this.run(db, id);
      if (run.state_version !== version) throw new WorkflowError('State version changed. Inspect the current run.');
      const state = await this.state(db, run);
      if (decision.kind === 'answer') {
        if (state.kind !== 'clarification' || state.questionId !== decision.questionId || run.wait_expired) {
          throw new WorkflowError('No matching, active clarification.');
        }
        const answer = answerSchema.parse(decision.answer);
        const fields = Object.keys(answer);
        if (!fields.every((field) => state.fields.includes(field as typeof state.fields[number]))) {
          throw new WorkflowError('Answer contains fields outside the current clarification.');
        }
        const request = requestSchema.parse({ ...requestSchema.parse(run.request), ...answer });
        await db.query('UPDATE runs SET request = $2 WHERE id = $1', [id, request]);
        await this.advance(db, run, runnable('INTAKE'), actor, 'clarification_answered', { questionId: state.questionId, fields, answer });
        return;
      }
      if (state.kind !== 'escalated') throw new WorkflowError('Run is not waiting for an escalation decision.');
      const operatorReason = reasonSchema.parse(decision.reason);
      if (decision.kind === 'close') {
        await this.advance(db, run, closed('operator_closed'), actor, 'escalation_closed', { operatorReason });
        return;
      }
      const { retryNode } = await this.permittedEscalation(db, run, state, await this.budget(db, id));
      if (!retryNode) throw new WorkflowError('The recorded escalation requires closure.');
      await this.advance(db, run, runnable(retryNode, state.context), actor, 'operator_retry', { operatorReason });
    });
  }

  async status(id: string) {
    return this.transaction(async (db) => {
      const run = await this.run(db, id);
      const budget = await this.budget(db, id);
      const { scenario, state_version, wait_until, clarification_rounds, lease_owner } = run;
      const current = await this.state(db, run);
      const state = current.kind === 'escalated' ? await this.permittedEscalation(db, run, current, budget) : current;
      const fixture = run.policy_version === 2 ? {
        executionMode: 'fixture', execution: await this.execution(db, id), fixtureUsage: await this.fixtureUsage(db, id),
      } : {};
      return { id, scenario, state_version, wait_until, clarification_rounds, lease_owner, state, ...fixture,
        usageMode, remaining: {
          attempts: budget.attempt_limit - budget.attempts_used, repairs: budget.repair_limit - budget.repairs_used,
          tokens: budget.token_limit - (fixture.fixtureUsage?.tokens ?? budget.tokens_charged + budget.tokens_reserved),
          costMicrodollars: fixture.fixtureUsage ? fixtureCostLimit - fixture.fixtureUsage.cost
            : budget.cost_limit - budget.cost_charged - budget.cost_reserved,
          executionMs: budget.time_limit_ms - budget.time_charged_ms - budget.time_reserved_ms,
        }, budget };
    });
  }

  async events(id: string, after: number) {
    if (!(await this.pool.query('SELECT id FROM runs WHERE id = $1', [id])).rowCount) throw new WorkflowError('Run not found.');
    return (await this.pool.query(
      `SELECT sequence, state_version, type, actor, details, recorded_at FROM run_events
       WHERE run_id = $1 AND sequence > $2 ORDER BY sequence LIMIT 100`, [id, after],
    )).rows;
  }
}
