"""Session-scoped preferences with compare-and-set updates."""

from alembic import op

revision = "0005_preferences"
down_revision = "0004_sessions"

READ = "member_settings(uuid, uuid)"
SAVE = "save_settings(uuid, uuid, integer, text, text)"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE public.account_settings (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            owner_id uuid UNIQUE NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
            theme text NOT NULL DEFAULT 'system' CHECK (theme IN ('system','light','dark')),
            locale text NOT NULL DEFAULT 'en' CHECK (locale IN ('en','en-IN','en-GB','en-US')),
            revision integer NOT NULL DEFAULT 1 CHECK (revision > 0),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("ALTER TABLE public.account_settings ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE public.account_settings FORCE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY manage ON public.account_settings TO navigator_migrate USING (true)
    """)
    op.execute(f"""
        CREATE FUNCTION public.{READ}
        RETURNS TABLE(email text, theme text, locale text, revision integer)
        LANGUAGE sql STABLE STRICT SECURITY DEFINER
        SET search_path = pg_catalog, pg_temp AS $$
            SELECT m.email, coalesce(a.theme, 'system'), coalesce(a.locale, 'en'),
                   coalesce(a.revision, 1)
            FROM public.session_email($1,$2) AS m(email)
            LEFT JOIN public.account_settings AS a ON a.owner_id=$2
            WHERE m.email IS NOT NULL
        $$
    """)
    op.execute(f"""
        CREATE FUNCTION public.{SAVE}
        RETURNS boolean LANGUAGE plpgsql SECURITY DEFINER
        SET search_path = pg_catalog, pg_temp AS $$
        BEGIN
            -- Lock the authenticated family so logout and save cannot cross.
            PERFORM 1 FROM public.sessions
                WHERE id=$1 AND owner_id=$2 AND revoked_at IS NULL AND expires_at>now()
                FOR UPDATE;
            IF NOT FOUND OR public.session_email($1,$2) IS NULL THEN
                RETURN NULL;
            END IF;
            -- Existing and new members have virtual defaults until their first edit.
            INSERT INTO public.account_settings(owner_id) VALUES ($2)
                ON CONFLICT (owner_id) DO NOTHING;
            UPDATE public.account_settings SET
                theme=coalesce($4,theme), locale=coalesce($5,locale),
                revision=revision+1, updated_at=clock_timestamp()
            WHERE owner_id=$2 AND revision=$3;
            RETURN FOUND;
        END $$
    """)
    for signature in (READ, SAVE):
        op.execute(f"REVOKE ALL ON FUNCTION public.{signature} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION public.{signature} TO navigator_app")


def downgrade() -> None:
    for signature in (READ, SAVE):
        op.execute(f"DROP FUNCTION public.{signature}")
    op.drop_table("account_settings", schema="public")
