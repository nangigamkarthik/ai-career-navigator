"""Allow the API role to register members without reading any accounts."""

from alembic import op

revision = "0002_users"
down_revision = "0001_baseline"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE public.users (
            id uuid PRIMARY KEY,
            email_key text COLLATE "C" NOT NULL UNIQUE
                CHECK (email_key = lower(btrim(email_key)) AND length(email_key) BETWEEN 3 AND 254),
            password_hash text NOT NULL CHECK (password_hash LIKE '$argon2id$%'),
            role text NOT NULL DEFAULT 'member' CHECK (role IN ('member','curator','evaluator')),
            state text NOT NULL DEFAULT 'active' CHECK (state IN ('active','deleting','disabled')),
            revision integer NOT NULL DEFAULT 1 CHECK (revision > 0),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("ALTER TABLE public.users ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE public.users FORCE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY register_member ON public.users FOR INSERT TO navigator_app
        WITH CHECK (role = 'member' AND state = 'active')
    """)
    op.execute("GRANT INSERT (id, email_key, password_hash) ON public.users TO navigator_app")


def downgrade() -> None:
    op.drop_table("users", schema="public")
