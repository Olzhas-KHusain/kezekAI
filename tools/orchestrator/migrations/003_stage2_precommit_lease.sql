BEGIN;

CREATE FUNCTION public.stage2_check_worker_lease_at_commit() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, pg_temp AS $guard$
DECLARE worker_finished boolean;
BEGIN
    -- Recovery abandons the attempt. Only worker finishes require a live lease.
    SELECT EXISTS (
        SELECT 1 FROM public.run_attempts
        WHERE run_id = OLD.id AND lease_epoch = OLD.lease_epoch
          AND state_version = OLD.state_version AND status = 'finished'
    ) INTO worker_finished;

    IF worker_finished AND OLD.lease_until <= clock_timestamp() THEN
        RAISE EXCEPTION 'Stage 2 worker lease expired before PostgreSQL pre-commit verification'
            USING ERRCODE = 'PZ201';
    END IF;
    RETURN NULL;
END;
$guard$;

CREATE CONSTRAINT TRIGGER stage2_worker_lease_precommit
    AFTER UPDATE ON public.runs
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW
    WHEN (OLD.policy_version = 2 AND OLD.lease_owner IS NOT NULL AND NEW.lease_owner IS NULL)
    EXECUTE FUNCTION public.stage2_check_worker_lease_at_commit();

COMMIT;
