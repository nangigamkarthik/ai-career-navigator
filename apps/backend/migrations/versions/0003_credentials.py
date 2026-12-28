"""Restrict pre-authentication reads to one active, normalized address."""

from alembic import op

revision = "0003_credentials"
down_revision = "0002_users"


def upgrade() -> None:
    # FORCE RLS also applies to the table owner running the definer function.
    op.execute("""
        CREATE POLICY lookup_active ON public.users FOR SELECT TO navigator_migrate
        USING (state = 'active')
    """)
    op.execute("""
        CREATE FUNCTION public.login_credential(text)
        RETURNS TABLE (user_id uuid, encoded text)
        LANGUAGE sql STABLE STRICT SECURITY DEFINER
        SET search_path = pg_catalog, pg_temp
        AS $$
            SELECT u.id, u.password_hash
            FROM public.users AS u
            WHERE u.email_key = $1 AND u.state = 'active'
        $$
    """)
    op.execute("REVOKE ALL ON FUNCTION public.login_credential(text) FROM PUBLIC")
    op.execute("GRANT EXECUTE ON FUNCTION public.login_credential(text) TO navigator_app")


def downgrade() -> None:
    op.execute("DROP FUNCTION public.login_credential(text)")
    op.execute("DROP POLICY lookup_active ON public.users")
