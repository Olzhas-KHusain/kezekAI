BEGIN;

CREATE TABLE runs (
    id uuid PRIMARY KEY,
    repository text NOT NULL,
    issue_number integer NOT NULL CHECK (issue_number > 0),
    idempotency_key text NOT NULL,
    request_digest text NOT NULL,
    request jsonb NOT NULL,
    scenario text NOT NULL,
    state text NOT NULL CHECK (state IN ('INTAKE','PM','ARCHITECT','DEVELOPER','QA_SECURITY',
        'WAITING_FOR_CLARIFICATION','ESCALATED','COMPLETED','CLOSED')),
    state_version integer NOT NULL DEFAULT 0 CHECK (state_version >= 0),
    graph_version integer NOT NULL DEFAULT 1 CHECK (graph_version > 0),
    policy_version integer NOT NULL DEFAULT 1 CHECK (policy_version > 0),
    event_sequence integer NOT NULL DEFAULT 0,
    clarification_rounds integer NOT NULL DEFAULT 0 CHECK (clarification_rounds BETWEEN 0 AND 2),
    available_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    wait_until timestamptz,
    lease_owner uuid,
    lease_until timestamptz,
    lease_epoch integer NOT NULL DEFAULT 0 CHECK (lease_epoch >= 0),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (repository, idempotency_key),
    CHECK ((lease_owner IS NULL) = (lease_until IS NULL)),
    CHECK ((state = 'WAITING_FOR_CLARIFICATION') = (wait_until IS NOT NULL))
);
CREATE UNIQUE INDEX runs_open_issue ON runs(repository, issue_number)
    WHERE state NOT IN ('COMPLETED', 'CLOSED');
CREATE INDEX runs_claim ON runs(available_at, created_at)
    WHERE state IN ('INTAKE','PM','ARCHITECT','DEVELOPER','QA_SECURITY');
CREATE INDEX runs_clarification_expiry ON runs(wait_until)
    WHERE state = 'WAITING_FOR_CLARIFICATION';

CREATE TABLE run_events (
    run_id uuid NOT NULL REFERENCES runs(id),
    sequence integer NOT NULL,
    state_version integer NOT NULL,
    type text NOT NULL,
    actor text NOT NULL,
    details jsonb NOT NULL CHECK (octet_length(details::text) <= 32768),
    recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (run_id, sequence)
);
CREATE TABLE run_checkpoints (
    run_id uuid NOT NULL REFERENCES runs(id),
    state_version integer NOT NULL,
    schema_version integer NOT NULL DEFAULT 1,
    state text NOT NULL,
    completed_node text,
    candidate_id text,
    payload jsonb NOT NULL CHECK (octet_length(payload::text) <= 65536),
    evidence jsonb NOT NULL CHECK (octet_length(evidence::text) <= 32768),
    recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (run_id, state_version)
);
CREATE TABLE run_budgets (
    run_id uuid PRIMARY KEY REFERENCES runs(id),
    attempt_limit integer NOT NULL DEFAULT 12,
    repair_limit integer NOT NULL DEFAULT 1,
    token_limit integer NOT NULL DEFAULT 20000,
    cost_limit integer NOT NULL DEFAULT 1000000,
    time_limit_ms integer NOT NULL DEFAULT 120000,
    attempts_used integer NOT NULL DEFAULT 0 CHECK (attempts_used BETWEEN 0 AND attempt_limit),
    repairs_used integer NOT NULL DEFAULT 0 CHECK (repairs_used BETWEEN 0 AND repair_limit),
    tokens_charged integer NOT NULL DEFAULT 0 CHECK (tokens_charged >= 0),
    tokens_reserved integer NOT NULL DEFAULT 0 CHECK (tokens_reserved >= 0),
    cost_charged integer NOT NULL DEFAULT 0 CHECK (cost_charged >= 0),
    cost_reserved integer NOT NULL DEFAULT 0 CHECK (cost_reserved >= 0),
    time_charged_ms integer NOT NULL DEFAULT 0 CHECK (time_charged_ms >= 0),
    time_reserved_ms integer NOT NULL DEFAULT 0 CHECK (time_reserved_ms >= 0),
    CONSTRAINT stage1_execution_policy CHECK (attempt_limit = 12 AND repair_limit = 1
        AND token_limit = 20000 AND cost_limit = 1000000 AND time_limit_ms = 120000),
    CHECK (tokens_charged + tokens_reserved <= token_limit),
    CHECK (cost_charged + cost_reserved <= cost_limit),
    CHECK (time_charged_ms + time_reserved_ms <= time_limit_ms)
);
CREATE TABLE run_attempts (
    run_id uuid NOT NULL REFERENCES runs(id),
    attempt_number integer NOT NULL CHECK (attempt_number > 0),
    state_version integer NOT NULL,
    lease_epoch integer NOT NULL,
    node text NOT NULL,
    status text NOT NULL CHECK (status IN ('running','finished','abandoned')),
    reserved_tokens integer NOT NULL CHECK (reserved_tokens >= 0),
    reserved_cost integer NOT NULL CHECK (reserved_cost >= 0),
    reserved_time_ms integer NOT NULL CHECK (reserved_time_ms > 0),
    charged_tokens integer CHECK (charged_tokens BETWEEN 0 AND reserved_tokens),
    charged_cost integer CHECK (charged_cost BETWEEN 0 AND reserved_cost),
    charged_time_ms integer CHECK (charged_time_ms BETWEEN 0 AND reserved_time_ms),
    outcome text,
    started_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    finished_at timestamptz,
    PRIMARY KEY (run_id, attempt_number),
    UNIQUE (run_id, lease_epoch),
    CHECK ((status = 'running') = (finished_at IS NULL))
);
CREATE UNIQUE INDEX run_attempts_running ON run_attempts(run_id) WHERE status = 'running';

REVOKE CREATE ON SCHEMA public FROM PUBLIC;
DO $grants$
DECLARE runtime_role name;
BEGIN
    CASE current_database()
        WHEN 'kezekai_orchestrator' THEN runtime_role := 'orchestrator_runtime';
        WHEN 'kezekai_orchestrator_test' THEN runtime_role := 'orchestrator_test_runtime';
        ELSE RAISE EXCEPTION 'Stage 1 migration requires an isolated orchestrator database';
    END CASE;
    EXECUTE format('GRANT USAGE ON SCHEMA public TO %I', runtime_role);
    EXECUTE format('GRANT SELECT, INSERT, UPDATE ON runs, run_attempts TO %I', runtime_role);
    EXECUTE format('GRANT SELECT, INSERT (run_id) ON run_budgets TO %I', runtime_role);
    EXECUTE format('GRANT UPDATE (attempts_used, repairs_used, tokens_charged, tokens_reserved,
        cost_charged, cost_reserved, time_charged_ms, time_reserved_ms) ON run_budgets TO %I', runtime_role);
    EXECUTE format('GRANT SELECT, INSERT ON run_events, run_checkpoints TO %I', runtime_role);
END;
$grants$;

COMMIT;
