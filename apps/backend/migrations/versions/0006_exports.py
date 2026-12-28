"""Durable account exports with separate API and worker capabilities."""

from alembic import op

revision = "0006_exports"
down_revision = "0005_preferences"

API = {
    "request_export(uuid,uuid,bytea)": """
        RETURNS uuid LANGUAGE plpgsql STRICT AS $$
        DECLARE job uuid;
        BEGIN
            PERFORM 1 FROM public.sessions WHERE id=$1 AND owner_id=$2
                AND revoked_at IS NULL AND expires_at>now() FOR UPDATE;
            IF NOT FOUND OR public.session_email($1,$2) IS NULL THEN RETURN NULL; END IF;
            -- Only one payload exists for account.v1. Bind the key to the originating
            -- family and keep the original revision even on an ambiguous POST retry.
            INSERT INTO public.background_jobs(owner_id,session_id,key_digest,settings_revision)
                SELECT $2,$1,$3,m.revision FROM public.member_settings($1,$2) m
                ON CONFLICT (owner_id,kind,key_digest) DO NOTHING RETURNING id INTO job;
            IF job IS NULL THEN
                SELECT id INTO job FROM public.background_jobs
                    WHERE owner_id=$2 AND kind='account.v1' AND key_digest=$3;
            END IF;
            RETURN job;
        END $$""",
    "read_export(uuid,uuid,uuid,boolean)": """
        RETURNS TABLE(authorized boolean, job_id uuid, state text, expiry timestamptz, payload bytea)
        LANGUAGE sql STABLE STRICT AS $$
            SELECT a.valid, j.id,
                CASE WHEN j.expires_at<=now() THEN 'expired' ELSE j.status END,
                j.expires_at, CASE WHEN $4 AND j.expires_at>now() THEN j.archive END
            FROM (SELECT public.session_email($1,$2) IS NOT NULL AS valid) a
            LEFT JOIN public.background_jobs j ON a.valid AND j.owner_id=$2
                AND j.session_id=$1 AND j.id=$3 AND j.kind='account.v1'
        $$""",
}

WORKER = {
    "claim_export()": """
        RETURNS TABLE(job_id uuid, lease uuid, member_id uuid, email text, member_role text,
                      joined timestamptz, theme text, locale text, revision integer)
        LANGUAGE plpgsql AS $$
        DECLARE j public.background_jobs;
        BEGIN
            SELECT b.* INTO j FROM public.background_jobs b
            WHERE b.kind='account.v1' AND b.expires_at>now() AND
                ((b.status='queued' AND b.run_after<=now()) OR
                 (b.status='running' AND b.lease_until<=now()))
            ORDER BY b.run_after,b.id LIMIT 1 FOR UPDATE SKIP LOCKED;
            IF NOT FOUND THEN RETURN; END IF;
            IF j.attempts>=3 OR NOT EXISTS (
                SELECT FROM public.member_settings(j.session_id,j.owner_id) m
                WHERE m.revision=j.settings_revision
            ) THEN
                UPDATE public.background_jobs SET
                    status=CASE WHEN attempts>=3 THEN 'failed' ELSE 'cancelled' END,
                    lease_token=NULL,lease_until=NULL WHERE id=j.id;
                RETURN;
            END IF;
            UPDATE public.background_jobs SET status='running', attempts=attempts+1,
                lease_token=gen_random_uuid(), lease_until=now()+interval '30 seconds'
                WHERE id=j.id RETURNING * INTO j;
            RETURN QUERY SELECT j.id,j.lease_token,u.id,m.email,u.role,u.created_at,
                m.theme,m.locale,m.revision
                FROM public.users u, public.member_settings(j.session_id,j.owner_id) m
                WHERE u.id=j.owner_id AND m.revision=j.settings_revision;
        END $$""",
    "finish_export(uuid,uuid,bytea)": """
        RETURNS boolean LANGUAGE plpgsql AS $$
        DECLARE j public.background_jobs;
                next_state text;
        BEGIN
            SELECT * INTO j FROM public.background_jobs
                WHERE id=$1 AND kind='account.v1' AND status='running' AND lease_token=$2
                FOR UPDATE;
            IF NOT FOUND THEN RETURN false; END IF;
            -- Serialize publication against logout and edits to these preferences.
            PERFORM FROM public.sessions WHERE id=j.session_id AND owner_id=j.owner_id FOR SHARE;
            IF NOT EXISTS (SELECT FROM public.member_settings(j.session_id,j.owner_id) m
                           WHERE m.revision=j.settings_revision) THEN
                next_state := 'cancelled';
            ELSIF $3 IS NOT NULL THEN next_state := 'succeeded';
            ELSIF j.attempts>=3 THEN next_state := 'failed';
            ELSE next_state := 'queued';
            END IF;
            UPDATE public.background_jobs SET status=next_state,lease_token=NULL,lease_until=NULL,
                run_after=now()+make_interval(secs=>power(2,attempts)+random()),
                archive=CASE WHEN next_state='succeeded' THEN $3 END
            WHERE id=j.id AND lease_until>clock_timestamp() AND expires_at>clock_timestamp();
            RETURN FOUND;
        END $$""",
    "sweep_exports()": """
        RETURNS void LANGUAGE plpgsql AS $$
        BEGIN
            UPDATE public.background_jobs SET archive=NULL,lease_until=NULL,lease_token=NULL,
                status='cancelled' WHERE kind='account.v1' AND expires_at<=now()
                AND (archive IS NOT NULL OR status IN ('queued','running'));
            DELETE FROM public.background_jobs WHERE kind='account.v1'
                AND created_at<=now()-interval '7 days';
        END $$""",
}


def upgrade() -> None:
    op.execute("ALTER TABLE public.sessions ADD CONSTRAINT session_owner UNIQUE(owner_id,id)")
    op.execute("""
        CREATE TABLE public.background_jobs (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            owner_id uuid NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
            session_id uuid NOT NULL,
            FOREIGN KEY(owner_id,session_id) REFERENCES public.sessions(owner_id,id) ON DELETE CASCADE,
            kind text NOT NULL DEFAULT 'account.v1' CHECK(kind='account.v1'),
            key_digest bytea NOT NULL CHECK(octet_length(key_digest)=32),
            UNIQUE(owner_id,kind,key_digest), UNIQUE(owner_id,id),
            settings_revision integer NOT NULL CHECK(settings_revision>0),
            created_at timestamptz NOT NULL DEFAULT now(),
            expires_at timestamptz NOT NULL DEFAULT now()+interval '1 hour',
            status text NOT NULL DEFAULT 'queued'
                CHECK(status IN ('queued','running','succeeded','failed','cancelled')),
            attempts integer NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 3),
            run_after timestamptz NOT NULL DEFAULT now(),
            lease_until timestamptz, lease_token uuid,
            archive bytea CHECK(octet_length(archive) BETWEEN 1 AND 8192),
            CHECK((status='succeeded')=(archive IS NOT NULL)),
            CHECK((status='running')=(lease_until IS NOT NULL)),
            CHECK((status='running')=(lease_token IS NOT NULL))
        )
    """)
    for index in (
        "job_session ON public.background_jobs(owner_id,session_id)",
        "job_queue ON public.background_jobs(run_after,id) WHERE status='queued'",
        "job_leases ON public.background_jobs(lease_until) WHERE status='running'",
        "job_expiry ON public.background_jobs(expires_at)",
        "job_retention ON public.background_jobs(created_at)",
    ):
        op.execute(f"CREATE INDEX {index}")
    op.execute("ALTER TABLE public.background_jobs ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE public.background_jobs FORCE ROW LEVEL SECURITY")
    op.execute("CREATE POLICY manage ON public.background_jobs TO navigator_migrate USING (true)")
    for role, functions in (("navigator_worker", WORKER), ("navigator_app", API)):
        for signature, body in functions.items():
            op.execute(
                f"CREATE FUNCTION public.{signature} {body} SECURITY DEFINER SET search_path=pg_catalog, pg_temp"
            )
            op.execute(f"REVOKE ALL ON FUNCTION public.{signature} FROM PUBLIC")
            op.execute(f"GRANT EXECUTE ON FUNCTION public.{signature} TO {role}")


def downgrade() -> None:
    for signature in (*API, *WORKER):
        op.execute(f"DROP FUNCTION public.{signature}")
    op.drop_table("background_jobs", schema="public")
    op.execute("ALTER TABLE public.sessions DROP CONSTRAINT session_owner")
