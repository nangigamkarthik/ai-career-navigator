"""Session families and single-use refresh credentials. No direct API table grants."""

from alembic import op

revision = "0004_sessions"
down_revision = "0003_credentials"

FUNCTIONS = {
    "start_family(uuid, uuid, bytea, bytea)": """
        RETURNS boolean LANGUAGE plpgsql AS $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM public.users WHERE id=$2 AND state='active') THEN
                RETURN false;
            END IF;
            DELETE FROM public.sessions WHERE expires_at <= now();
            INSERT INTO public.sessions (id, owner_id, csrf_nonce)
                VALUES ($1, $2, $3);
            INSERT INTO public.refresh_tokens (session_id, digest) VALUES ($1, $4);
            RETURN true;
        END $$""",
    "lock_refresh(bytea)": """
        RETURNS TABLE (sid uuid, member_id uuid, nonce bytea, used boolean, expires timestamptz)
        LANGUAGE sql AS $$
            SELECT s.id, s.owner_id, s.csrf_nonce, t.used_at IS NOT NULL, s.expires_at
            FROM public.refresh_tokens t
            JOIN public.sessions s ON s.id=t.session_id
            JOIN public.users u ON u.id=s.owner_id
            WHERE t.digest=$1 AND s.revoked_at IS NULL AND s.expires_at > now()
                AND u.state='active'
            FOR UPDATE OF s, t
        $$""",
    "rotate_refresh(uuid, bytea, bytea)": """
        RETURNS boolean LANGUAGE plpgsql AS $$
        BEGIN
            UPDATE public.refresh_tokens SET used_at=now()
                WHERE session_id=$1 AND digest=$2 AND used_at IS NULL;
            IF NOT FOUND THEN RETURN false; END IF;
            INSERT INTO public.refresh_tokens (session_id, digest) VALUES ($1, $3);
            RETURN true;
        END $$""",
    "revoke_family(uuid, bytea)": """
        RETURNS void LANGUAGE sql AS $$
            UPDATE public.sessions SET revoked_at=now()
            WHERE id=$1 AND EXISTS (
                SELECT 1 FROM public.refresh_tokens WHERE session_id=$1 AND digest=$2
            )
        $$""",
    "session_email(uuid, uuid)": """
        RETURNS text LANGUAGE sql STABLE AS $$
            SELECT u.email_key FROM public.sessions s JOIN public.users u ON u.id=s.owner_id
            WHERE s.id=$1 AND s.owner_id=$2 AND u.state='active'
                AND s.revoked_at IS NULL AND s.expires_at > now()
        $$""",
}


def upgrade() -> None:
    op.execute("""
        CREATE TABLE public.sessions (
            id uuid PRIMARY KEY,
            owner_id uuid NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
            csrf_nonce bytea NOT NULL CHECK (octet_length(csrf_nonce)=32),
            created_at timestamptz NOT NULL DEFAULT now(),
            expires_at timestamptz NOT NULL DEFAULT now() + interval '336 hours',
            revoked_at timestamptz
        )
    """)
    op.execute("CREATE INDEX sessions_owner ON public.sessions(owner_id,expires_at)")
    op.execute("CREATE INDEX sessions_expiry ON public.sessions(expires_at)")
    op.execute("""
        CREATE TABLE public.refresh_tokens (
            digest bytea PRIMARY KEY CHECK (octet_length(digest)=32),
            session_id uuid NOT NULL REFERENCES public.sessions(id) ON DELETE CASCADE,
            used_at timestamptz
        )
    """)
    op.execute("CREATE INDEX refresh_family ON public.refresh_tokens(session_id)")
    op.execute("""
        CREATE UNIQUE INDEX single_current ON public.refresh_tokens(session_id)
        WHERE used_at IS NULL
    """)
    for table in ("sessions", "refresh_tokens"):
        op.execute(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE public.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY manage ON public.{table} TO navigator_migrate USING (true)")
    for signature, body in FUNCTIONS.items():
        op.execute(
            f"CREATE FUNCTION public.{signature} {body} STRICT SECURITY DEFINER SET search_path=pg_catalog, pg_temp"
        )
        op.execute(f"REVOKE ALL ON FUNCTION public.{signature} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION public.{signature} TO navigator_app")


def downgrade() -> None:
    for signature in FUNCTIONS:
        op.execute(f"DROP FUNCTION public.{signature}")
    op.drop_table("refresh_tokens", schema="public")
    op.drop_table("sessions", schema="public")
