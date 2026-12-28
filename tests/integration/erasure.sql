-- Disposable database only. The worker is paused and all fault injection rolls back.
BEGIN;
CREATE FUNCTION pg_temp.fail_marker() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'simulated marker failure';
END $$;
CREATE TRIGGER fail_once BEFORE INSERT ON erasure_markers
FOR EACH ROW EXECUTE FUNCTION pg_temp.fail_marker();

DO $$
DECLARE target uuid;
BEGIN
    SELECT id INTO STRICT target FROM users WHERE email_key='erase@example.com' AND state='deleting';
    ASSERT (SELECT count(*)=2 AND bool_and(revoked_at IS NOT NULL)
            FROM sessions WHERE owner_id=target);
    ASSERT NOT has_function_privilege('navigator_app','erase_next()','EXECUTE');
    ASSERT NOT has_function_privilege('navigator_worker','request_erasure(uuid,uuid,integer)','EXECUTE');
    ASSERT NOT has_table_privilege('navigator_worker','users','DELETE');
    ASSERT NOT has_table_privilege('navigator_app','erasure_markers','SELECT');
    ASSERT NOT start_family(gen_random_uuid(),target,sha256('nonce'),sha256('token'));
    ASSERT erase_next()='retry';
    ASSERT (SELECT erase_attempts=1 AND erase_after>now() AND state='deleting'
            FROM users WHERE id=target);
    ASSERT (SELECT count(*)=1 FROM background_jobs WHERE owner_id=target);
    ASSERT erase_next()='idle';
    ASSERT NOT EXISTS(SELECT FROM erasure_markers);
    UPDATE users SET updated_at=now()-interval '25 hours',erase_after=now() WHERE id=target;
    ASSERT sweep_erasure();
END $$;
DROP TRIGGER fail_once ON erasure_markers;
DO $$
DECLARE target uuid;
BEGIN
    SELECT id INTO STRICT target FROM users WHERE state='deleting';
    ASSERT erase_next()='erased';
    ASSERT erase_next()='idle';
    ASSERT NOT EXISTS(SELECT FROM sessions WHERE owner_id=target);
    ASSERT NOT EXISTS(SELECT FROM account_settings WHERE owner_id=target);
    ASSERT NOT EXISTS(SELECT FROM background_jobs WHERE owner_id=target);
    ASSERT EXISTS(SELECT FROM users WHERE email_key='session@example.com' AND state='active');
    ASSERT NOT sweep_erasure();
    ASSERT EXISTS(SELECT FROM erasure_markers WHERE erased_id=target);
    UPDATE erasure_markers SET erased_at=now()-interval '31 days';
    PERFORM sweep_erasure();
    ASSERT NOT EXISTS(SELECT FROM erasure_markers);
END $$;
ROLLBACK;
