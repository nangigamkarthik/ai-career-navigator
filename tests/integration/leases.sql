-- Use an uncommitted synthetic family so the real worker cannot see these jobs.
BEGIN;
DO $$
DECLARE
    member uuid;
    sid uuid := gen_random_uuid();
    job uuid;
    first_lease uuid;
    next_lease uuid;
BEGIN
    SELECT id INTO STRICT member FROM users WHERE email_key='session@example.com';
    INSERT INTO sessions(id,owner_id,csrf_nonce) VALUES(sid,member,sha256(uuid_send(sid)));
    job := request_export(sid,member,sha256('one'));
    SELECT lease INTO STRICT first_lease FROM claim_export() WHERE job_id=job;
    ASSERT NOT EXISTS(SELECT FROM claim_export());
    UPDATE background_jobs SET lease_until=now()-interval '1 second' WHERE id=job;
    SELECT lease INTO STRICT next_lease FROM claim_export() WHERE job_id=job;
    ASSERT first_lease<>next_lease;
    ASSERT NOT finish_export(job,first_lease,'stale');
    ASSERT finish_export(job,next_lease,NULL);
    ASSERT (SELECT status='queued' AND run_after>now() FROM background_jobs WHERE id=job);
    UPDATE background_jobs SET run_after=now() WHERE id=job;
    SELECT lease INTO STRICT next_lease FROM claim_export() WHERE job_id=job;
    ASSERT finish_export(job,next_lease,NULL);
    ASSERT (SELECT attempts=3 AND status='failed' AND archive IS NULL FROM background_jobs WHERE id=job);

    job := request_export(sid,member,sha256('two'));
    SELECT lease INTO STRICT next_lease FROM claim_export() WHERE job_id=job;
    UPDATE account_settings SET revision=revision+1 WHERE owner_id=member;
    ASSERT finish_export(job,next_lease,'old');
    ASSERT (SELECT status='cancelled' AND archive IS NULL FROM background_jobs WHERE id=job);

    job := request_export(sid,member,sha256('three'));
    SELECT lease INTO STRICT next_lease FROM claim_export() WHERE job_id=job;
    ASSERT finish_export(job,next_lease,'fixture');
    UPDATE background_jobs SET expires_at=now() WHERE id=job;
    ASSERT (SELECT state='expired' AND payload IS NULL FROM read_export(sid,member,job,true));
    PERFORM sweep_exports();
    ASSERT (SELECT archive IS NULL FROM background_jobs WHERE id=job);
    UPDATE background_jobs SET created_at=now()-interval '8 days' WHERE id=job;
    PERFORM sweep_exports();
    ASSERT NOT EXISTS(SELECT FROM background_jobs WHERE id=job);
END $$;
ROLLBACK;
