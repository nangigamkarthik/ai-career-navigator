"""Disable access immediately and use the deleting user row as durable cleanup work."""

from alembic import op

revision = "0007_erasure"
down_revision = "0006_exports"


def family_lock(enabled: bool) -> None:
    # Synchronize a login that already verified its password with the state transition.
    lock = "FOR SHARE" if enabled else ""
    op.execute(f"""
        CREATE OR REPLACE FUNCTION public.start_family(uuid,uuid,bytea,bytea)
        RETURNS boolean LANGUAGE plpgsql STRICT SECURITY DEFINER
        SET search_path=pg_catalog,pg_temp AS $$
        BEGIN
            PERFORM FROM public.users WHERE id=$2 AND state='active' {lock};
            IF NOT FOUND THEN RETURN false; END IF;
            DELETE FROM public.sessions WHERE expires_at<=now();
            INSERT INTO public.sessions(id,owner_id,csrf_nonce) VALUES ($1,$2,$3);
            INSERT INTO public.refresh_tokens(session_id,digest) VALUES ($1,$4);
            RETURN true;
        END $$
    """)


def upgrade() -> None:
    op.execute("""
        ALTER TABLE public.users
            ADD COLUMN erase_after timestamptz,
            ADD COLUMN erase_attempts integer NOT NULL DEFAULT 0 CHECK (erase_attempts>=0)
    """)
    op.execute("""
        CREATE INDEX users_erasure ON public.users(erase_after,id) WHERE state='deleting'
    """)
    op.execute("""
        CREATE POLICY view_deleting ON public.users FOR SELECT TO navigator_migrate
        USING (state='deleting')
    """)
    op.execute("""
        CREATE POLICY disable_account ON public.users FOR UPDATE TO navigator_migrate
        USING (state IN ('active','deleting')) WITH CHECK (state='deleting' AND erase_after IS NOT NULL)
    """)
    op.execute("""
        CREATE POLICY purge_account ON public.users FOR DELETE TO navigator_migrate
        USING (state='deleting' AND erase_after IS NOT NULL)
    """)
    op.execute("""
        CREATE TABLE public.erasure_markers (
            erased_id uuid PRIMARY KEY,
            erased_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX marker_expiry ON public.erasure_markers(erased_at)")
    op.execute("ALTER TABLE public.erasure_markers ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE public.erasure_markers FORCE ROW LEVEL SECURITY")
    op.execute("CREATE POLICY manage ON public.erasure_markers TO navigator_migrate USING(true)")
    family_lock(True)
    op.execute("""
        CREATE FUNCTION public.request_erasure(uuid,uuid,integer)
        RETURNS boolean LANGUAGE plpgsql STRICT SECURITY DEFINER
        SET search_path=pg_catalog,pg_temp AS $$
        BEGIN
            -- Block a new login's FOR SHARE, but let an in-flight settings insert
            -- finish its foreign key check before we take the session locks.
            PERFORM FROM public.users WHERE id=$2 AND state='active' FOR NO KEY UPDATE;
            IF NOT FOUND THEN RETURN NULL; END IF;
            -- Block concurrent changes from every family before checking the saved revision.
            PERFORM FROM public.sessions WHERE owner_id=$2 ORDER BY id FOR UPDATE;
            IF public.session_email($1,$2) IS NULL THEN RETURN NULL; END IF;
            IF NOT EXISTS (SELECT FROM public.member_settings($1,$2) m WHERE m.revision=$3)
                THEN RETURN false;
            END IF;
            UPDATE public.users SET state='deleting',updated_at=now(),erase_after=now(),
                revision=revision+1 WHERE id=$2 AND state='active';
            IF NOT FOUND THEN RETURN NULL; END IF;
            UPDATE public.sessions SET revoked_at=now() WHERE owner_id=$2 AND revoked_at IS NULL;
            RETURN true;
        END $$
    """)
    op.execute("""
        CREATE FUNCTION public.erase_next()
        RETURNS text LANGUAGE plpgsql SECURITY DEFINER
        SET search_path=pg_catalog,pg_temp AS $$
        DECLARE target uuid;
        BEGIN
            -- Keep this lock through cleanup. All live data is in this database.
            SELECT id INTO target FROM public.users
                WHERE state='deleting' AND erase_after<=now()
                ORDER BY erase_after,id LIMIT 1 FOR UPDATE SKIP LOCKED;
            IF NOT FOUND THEN RETURN 'idle'; END IF;
            BEGIN
                DELETE FROM public.users WHERE id=target AND state='deleting';
                IF NOT FOUND THEN RAISE EXCEPTION 'Erasure blocked'; END IF;
                INSERT INTO public.erasure_markers(erased_id) VALUES (target);
                RETURN 'erased';
            EXCEPTION WHEN OTHERS THEN
                -- Roll back every cascade together. Keep the account disabled and retry.
                UPDATE public.users SET erase_attempts=erase_attempts+1,
                    erase_after=now()+make_interval(secs=>power(2,least(erase_attempts+1,9))+random())
                    WHERE id=target AND state='deleting';
                RETURN 'retry';
            END;
        END $$
    """)
    op.execute("""
        CREATE FUNCTION public.sweep_erasure()
        RETURNS boolean LANGUAGE plpgsql SECURITY DEFINER
        SET search_path=pg_catalog,pg_temp AS $$
        BEGIN
            DELETE FROM public.erasure_markers WHERE erased_at<=now()-interval '30 days';
            RETURN EXISTS(SELECT FROM public.users
                WHERE state='deleting' AND updated_at<=now()-interval '24 hours');
        END $$
    """)
    for signature, role in (
        ("request_erasure(uuid,uuid,integer)", "navigator_app"),
        ("erase_next()", "navigator_worker"),
        ("sweep_erasure()", "navigator_worker"),
    ):
        op.execute(f"REVOKE ALL ON FUNCTION public.{signature} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION public.{signature} TO {role}")


def downgrade() -> None:
    op.execute("""
        DO $$ BEGIN
            IF EXISTS(SELECT FROM public.users WHERE state='deleting')
               OR EXISTS(SELECT FROM public.erasure_markers) THEN
                RAISE EXCEPTION 'Pending erasure or retained markers prevent downgrade';
            END IF;
        END $$
    """)
    for signature in ("request_erasure(uuid,uuid,integer)", "erase_next()", "sweep_erasure()"):
        op.execute(f"DROP FUNCTION public.{signature}")
    family_lock(False)
    op.drop_table("erasure_markers", schema="public")
    for policy in ("disable_account", "view_deleting", "purge_account"):
        op.execute(f"DROP POLICY {policy} ON public.users")
    op.execute("ALTER TABLE public.users DROP COLUMN erase_after, DROP COLUMN erase_attempts")
