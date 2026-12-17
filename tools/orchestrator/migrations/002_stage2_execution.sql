BEGIN;

CREATE TABLE stage2_runs (
    run_id uuid PRIMARY KEY REFERENCES runs(id),
    issue_snapshot jsonb NOT NULL CHECK (octet_length(issue_snapshot::text) <= 4096),
    base_sha text NOT NULL CHECK (base_sha ~ '^[0-9a-f]{40}$')
);

CREATE TABLE stage2_requests (
    run_id uuid NOT NULL REFERENCES stage2_runs(run_id),
    attempt_number integer NOT NULL,
    ordinal integer NOT NULL CHECK (ordinal BETWEEN 1 AND 8),
    input_tokens integer NOT NULL CHECK (input_tokens BETWEEN 1 AND 20000),
    output_limit integer NOT NULL CHECK (output_limit BETWEEN 1 AND 20000),
    reserved_cost integer NOT NULL CHECK (reserved_cost BETWEEN 1 AND 100000),
    status text NOT NULL DEFAULT 'in_flight' CHECK (status IN ('in_flight', 'settled', 'unknown')),
    cached_tokens integer CHECK (cached_tokens BETWEEN 0 AND input_tokens),
    output_tokens integer CHECK (output_tokens BETWEEN 0 AND output_limit),
    reasoning_tokens integer CHECK (reasoning_tokens BETWEEN 0 AND output_tokens),
    charged_cost integer CHECK (charged_cost BETWEEN 0 AND reserved_cost),
    PRIMARY KEY (run_id, attempt_number, ordinal),
    FOREIGN KEY (run_id, attempt_number) REFERENCES run_attempts(run_id, attempt_number),
    CHECK (reserved_cost = input_tokens * 2 + output_limit * 8),
    CHECK (charged_cost = input_tokens * 2 - cached_tokens + output_tokens * 8),
    CHECK (
        (status = 'settled' AND cached_tokens IS NOT NULL AND output_tokens IS NOT NULL
           AND reasoning_tokens IS NOT NULL AND charged_cost IS NOT NULL)
        OR (status <> 'settled' AND cached_tokens IS NULL AND output_tokens IS NULL
           AND reasoning_tokens IS NULL AND charged_cost IS NULL)
    )
);

CREATE TABLE stage2_leases (
    run_id uuid NOT NULL REFERENCES stage2_runs(run_id),
    attempt_number integer NOT NULL,
    state_version integer NOT NULL,
    epoch integer NOT NULL,
    worker uuid NOT NULL,
    lease_until timestamptz NOT NULL,
    execution_until timestamptz NOT NULL,
    capability uuid NOT NULL DEFAULT gen_random_uuid(),
    PRIMARY KEY (run_id, epoch),
    FOREIGN KEY (run_id, attempt_number) REFERENCES run_attempts(run_id, attempt_number)
);

CREATE FUNCTION stage2_guard_fixture_lease() RETURNS trigger LANGUAGE plpgsql AS $guard$
BEGIN
    IF NEW.state_version NOT BETWEEN OLD.state_version AND OLD.state_version + 1
        OR (NEW.lease_epoch <> OLD.lease_epoch AND (
            OLD.lease_owner IS NOT NULL OR NEW.lease_owner IS NULL OR NEW.lease_epoch <> OLD.lease_epoch + 1))
        OR (NEW.lease_owner IS NOT NULL AND NEW.lease_epoch = OLD.lease_epoch AND (
            NEW.lease_owner IS DISTINCT FROM OLD.lease_owner OR NEW.lease_until > OLD.lease_until))
        OR (NEW.lease_owner IS NOT NULL AND NEW.lease_epoch <> OLD.lease_epoch
            AND NEW.lease_until > clock_timestamp() + interval '45 seconds') THEN
        RAISE EXCEPTION 'Invalid Stage 2 lease change' USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END;
$guard$;

CREATE TRIGGER stage2_fixture_lease_guard BEFORE UPDATE ON runs
    FOR EACH ROW WHEN (OLD.policy_version = 2) EXECUTE FUNCTION stage2_guard_fixture_lease();

CREATE FUNCTION stage2_register_lease(p_run uuid, p_attempt integer, p_worker uuid, p_epoch integer, p_version integer)
RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $register$
DECLARE result uuid;
BEGIN
    PERFORM 1 FROM public.runs WHERE id = p_run FOR UPDATE;
    INSERT INTO public.stage2_leases (run_id, attempt_number, state_version, epoch, worker, lease_until, execution_until)
    SELECT r.id, a.attempt_number, p_version, p_epoch, p_worker, r.lease_until,
           a.started_at + a.reserved_time_ms * interval '1 millisecond'
    FROM public.runs r JOIN public.run_attempts a ON a.run_id = r.id
    WHERE r.id = p_run AND r.policy_version = 2 AND r.state_version = p_version
      AND r.lease_owner = p_worker AND r.lease_epoch = p_epoch AND r.lease_until > clock_timestamp()
      AND a.attempt_number = p_attempt AND a.lease_epoch = p_epoch AND a.state_version = p_version
      AND a.status = 'running' AND a.reserved_time_ms <= 30000
    RETURNING capability INTO result;
    IF NOT FOUND THEN RAISE EXCEPTION 'Invalid Stage 2 lease registration' USING ERRCODE = '42501'; END IF;
    RETURN result;
END;
$register$;

CREATE FUNCTION stage2_request_audit(p_run uuid, p_type text, p_worker uuid, p_details jsonb)
RETURNS void LANGUAGE plpgsql SET search_path = pg_catalog, pg_temp AS $audit$
BEGIN
    WITH next_event AS (
        UPDATE public.runs SET event_sequence = event_sequence + 1, updated_at = clock_timestamp()
        WHERE id = p_run RETURNING event_sequence, state_version
    )
    INSERT INTO public.run_events (run_id, sequence, state_version, type, actor, details)
    SELECT p_run, event_sequence, state_version, p_type, p_worker::text, p_details FROM next_event;
END;
$audit$;

CREATE FUNCTION stage2_guard_request_audit() RETURNS trigger LANGUAGE plpgsql SET search_path = pg_catalog, pg_temp AS $audit_guard$
BEGIN
    IF current_user IN ('orchestrator_runtime', 'orchestrator_test_runtime') THEN
        RAISE EXCEPTION 'Stage 2 request audit must be written by PostgreSQL settlement' USING ERRCODE = '42501';
    END IF;
    RETURN NEW;
END;
$audit_guard$;

CREATE TRIGGER stage2_request_audit_guard BEFORE INSERT ON run_events
    FOR EACH ROW WHEN (NEW.type IN ('fixture_request_settled', 'fixture_requests_quarantined'))
    EXECUTE FUNCTION stage2_guard_request_audit();

CREATE FUNCTION stage2_settle_request(p_run uuid, p_attempt integer, p_ordinal integer, p_worker uuid,
    p_epoch integer, p_version integer, p_capability uuid, p_input integer, p_cached integer,
    p_output integer, p_reasoning integer)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $settle$
DECLARE deadline timestamptz;
DECLARE cost integer;
BEGIN
    PERFORM 1 FROM public.runs WHERE id = p_run FOR UPDATE;
    SELECT least(r.lease_until, l.lease_until, l.execution_until) INTO deadline
    FROM public.runs r JOIN public.stage2_leases l ON l.run_id = r.id AND l.epoch = r.lease_epoch
    JOIN public.run_attempts a ON a.run_id = l.run_id AND a.attempt_number = l.attempt_number
    WHERE r.id = p_run AND r.policy_version = 2 AND r.state_version = p_version AND r.lease_owner = p_worker
      AND r.lease_epoch = p_epoch AND l.attempt_number = p_attempt AND l.worker = p_worker
      AND l.state_version = p_version AND l.capability = p_capability
      AND a.status = 'running' AND a.lease_epoch = p_epoch AND a.state_version = p_version;
    IF deadline IS NULL OR deadline <= clock_timestamp() THEN
        RAISE EXCEPTION 'Stage 2 attempt is no longer authorized for settlement' USING ERRCODE = '42501';
    END IF;
    IF p_input NOT BETWEEN 1 AND 20000 OR p_cached NOT BETWEEN 0 AND p_input
       OR p_output NOT BETWEEN 0 AND 20000 OR p_reasoning NOT BETWEEN 0 AND p_output THEN
        RAISE EXCEPTION 'Invalid Stage 2 request usage' USING ERRCODE = '23514';
    END IF;
    cost := p_input * 2 - p_cached + p_output * 8;
    UPDATE public.stage2_requests SET status = 'settled', cached_tokens = p_cached, output_tokens = p_output,
        reasoning_tokens = p_reasoning, charged_cost = cost
    WHERE run_id = p_run AND attempt_number = p_attempt AND ordinal = p_ordinal AND status = 'in_flight'
      AND input_tokens = p_input AND output_limit >= p_output AND reserved_cost >= cost;
    IF NOT FOUND THEN RAISE EXCEPTION 'Fixture usage cannot be settled against its reservation' USING ERRCODE = '23514'; END IF;
    PERFORM public.stage2_request_audit(p_run, 'fixture_request_settled', p_worker, jsonb_build_object(
        'attempt', p_attempt, 'epoch', p_epoch, 'ordinal', p_ordinal, 'cost', cost, 'usageMode', 'simulated',
        'usage', jsonb_build_object('input', p_input, 'cached', p_cached, 'output', p_output, 'reasoning', p_reasoning)));
    IF deadline <= clock_timestamp() THEN
        RAISE EXCEPTION 'Stage 2 attempt is no longer authorized for settlement' USING ERRCODE = '42501';
    END IF;
END;
$settle$;

CREATE FUNCTION stage2_quarantine_requests(p_run uuid, p_epoch integer, p_capability uuid)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $quarantine$
DECLARE lease_record record;
DECLARE affected integer;
BEGIN
    PERFORM 1 FROM public.runs WHERE id = p_run FOR UPDATE;
    SELECT l.worker, l.attempt_number INTO lease_record
    FROM public.stage2_leases l JOIN public.runs r ON r.id = l.run_id AND r.lease_epoch = l.epoch
    WHERE r.id = p_run AND r.policy_version = 2 AND l.epoch = p_epoch
      AND r.state_version = l.state_version AND r.lease_owner = l.worker
      AND (l.capability = p_capability OR least(r.lease_until, l.lease_until) <= clock_timestamp());
    IF NOT FOUND THEN RAISE EXCEPTION 'Stage 2 attempt is no longer authorized for quarantine' USING ERRCODE = '42501'; END IF;
    UPDATE public.stage2_requests SET status = 'unknown'
    WHERE run_id = p_run AND attempt_number = lease_record.attempt_number AND status = 'in_flight';
    GET DIAGNOSTICS affected = ROW_COUNT;
    IF affected > 0 THEN
        PERFORM public.stage2_request_audit(p_run, 'fixture_requests_quarantined', lease_record.worker,
            jsonb_build_object('attempt', lease_record.attempt_number, 'epoch', p_epoch, 'count', affected, 'usageMode', 'simulated'));
    END IF;
END;
$quarantine$;

REVOKE ALL ON FUNCTION stage2_request_audit(uuid, text, uuid, jsonb) FROM PUBLIC;
REVOKE ALL ON FUNCTION stage2_register_lease(uuid, integer, uuid, integer, integer) FROM PUBLIC;
REVOKE ALL ON FUNCTION stage2_settle_request(uuid, integer, integer, uuid, integer, integer, uuid, integer, integer, integer, integer) FROM PUBLIC;
REVOKE ALL ON FUNCTION stage2_quarantine_requests(uuid, integer, uuid) FROM PUBLIC;

CREATE FUNCTION stage2_enforce_reservation() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $reservation$
DECLARE
    prior_tokens integer;
    prior_cost integer;
    unresolved boolean;
BEGIN
    PERFORM 1 FROM public.runs WHERE id = NEW.run_id AND policy_version = 2 FOR UPDATE;
    IF NOT FOUND OR NOT EXISTS (
        SELECT 1 FROM public.runs r JOIN public.stage2_leases l ON l.run_id = r.id AND l.epoch = r.lease_epoch
        JOIN public.run_attempts a ON a.run_id = l.run_id AND a.attempt_number = l.attempt_number
        WHERE r.id = NEW.run_id AND least(r.lease_until, l.lease_until, l.execution_until) > clock_timestamp()
          AND r.lease_owner = l.worker AND r.state_version = l.state_version AND a.state_version = l.state_version
          AND a.attempt_number = NEW.attempt_number AND a.lease_epoch = l.epoch AND a.status = 'running'
    ) THEN
        RAISE EXCEPTION 'Stage 2 request requires an active attempt' USING ERRCODE = '23514';
    END IF;
    SELECT COALESCE(sum(input_tokens + COALESCE(output_tokens, output_limit)), 0),
           COALESCE(sum(COALESCE(charged_cost, reserved_cost)), 0),
           COALESCE(bool_or(status = 'unknown'), false)
    INTO prior_tokens, prior_cost, unresolved
    FROM public.stage2_requests WHERE run_id = NEW.run_id;
    IF unresolved OR prior_tokens + NEW.input_tokens + NEW.output_limit > 20000
        OR prior_cost + NEW.reserved_cost > 100000 THEN
        RAISE EXCEPTION 'Stage 2 fixture budget cannot cover the reservation' USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END;
$reservation$;

CREATE TRIGGER stage2_request_reservation
    BEFORE INSERT ON stage2_requests FOR EACH ROW EXECUTE FUNCTION stage2_enforce_reservation();

CREATE FUNCTION stage2_enforce_settlement() RETURNS trigger LANGUAGE plpgsql AS $settlement$
BEGIN
    IF OLD.status <> 'in_flight' OR NEW.status NOT IN ('settled', 'unknown') THEN
        RAISE EXCEPTION 'Stage 2 request is already final or cannot transition' USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END;
$settlement$;

CREATE TRIGGER stage2_request_settlement
    BEFORE UPDATE ON stage2_requests FOR EACH ROW EXECUTE FUNCTION stage2_enforce_settlement();

DO $grants$
DECLARE runtime_role name;
BEGIN
    CASE current_database()
        WHEN 'kezekai_orchestrator' THEN runtime_role := 'orchestrator_runtime';
        WHEN 'kezekai_orchestrator_test' THEN runtime_role := 'orchestrator_test_runtime';
        ELSE RAISE EXCEPTION 'Stage 2 migration requires an isolated orchestrator database';
    END CASE;
    EXECUTE format('REVOKE UPDATE ON runs FROM %I', runtime_role);
    EXECUTE format('GRANT UPDATE (request, state, state_version, event_sequence, clarification_rounds,
        available_at, wait_until, lease_owner, lease_until, lease_epoch, updated_at) ON runs TO %I', runtime_role);
    EXECUTE format('REVOKE UPDATE ON run_attempts FROM %I', runtime_role);
    EXECUTE format('GRANT UPDATE (status, charged_tokens, charged_cost, charged_time_ms, outcome, finished_at)
        ON run_attempts TO %I', runtime_role);
    EXECUTE format('GRANT SELECT, INSERT ON stage2_runs TO %I', runtime_role);
    EXECUTE format('GRANT SELECT, INSERT (run_id, attempt_number, ordinal, input_tokens, output_limit, reserved_cost)
        ON stage2_requests TO %I', runtime_role);
    EXECUTE format('GRANT EXECUTE ON FUNCTION stage2_register_lease(uuid, integer, uuid, integer, integer),
        stage2_settle_request(uuid, integer, integer, uuid, integer, integer, uuid, integer, integer, integer, integer),
        stage2_quarantine_requests(uuid, integer, uuid) TO %I', runtime_role);
END;
$grants$;

COMMIT;
