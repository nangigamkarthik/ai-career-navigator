"""Immutable job revisions and replayable comparisons."""

from alembic import op

revision = "0010_matching"
down_revision = "0009_documents"


def upgrade():
    op.execute(
        "ALTER TABLE public.documents ADD CONSTRAINT documents_owner_key UNIQUE(owner_id,id)"
    )
    op.execute("""
        CREATE TABLE public.job_descriptions(
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          owner_id uuid NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
          series_id uuid NOT NULL, number integer NOT NULL CHECK(number>0),
          title text NOT NULL, company text, raw_text text NOT NULL CHECK(length(raw_text) BETWEEN 1 AND 50000),
          confirmed boolean NOT NULL, requirements jsonb NOT NULL CHECK(jsonb_typeof(requirements)='array'),
          warnings jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT now(),
          UNIQUE(owner_id,series_id,number),UNIQUE(owner_id,id)
        )
    """)
    op.execute("""
        CREATE TABLE public.match_analyses(
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),owner_id uuid NOT NULL,
          job_id uuid NOT NULL,snapshot_id uuid NOT NULL,document_id uuid,
          inputs jsonb NOT NULL, policy text NOT NULL, evaluated_on date NOT NULL,
          digest bytea NOT NULL, breakdown jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT now(),
          FOREIGN KEY(owner_id,job_id) REFERENCES public.job_descriptions(owner_id,id) ON DELETE CASCADE,
          FOREIGN KEY(owner_id,snapshot_id) REFERENCES public.profile_snapshots(owner_id,id) ON DELETE CASCADE,
          FOREIGN KEY(owner_id,document_id) REFERENCES public.documents(owner_id,id) ON DELETE CASCADE,
          UNIQUE(owner_id,digest,policy,evaluated_on)
        )
    """)
    op.execute("CREATE INDEX recent_matches ON public.match_analyses(owner_id,created_at DESC)")
    for table, access in (
        ("job_descriptions", "SELECT,INSERT,DELETE"),
        ("match_analyses", "SELECT,INSERT"),
    ):
        op.execute(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE public.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"""CREATE POLICY private ON public.{table} TO navigator_app USING(
            owner_id=nullif(current_setting('navigator.owner',true),'')::uuid
            AND public.session_email(nullif(current_setting('navigator.sid',true),'')::uuid,owner_id) IS NOT NULL)""")
        op.execute(f"GRANT {access} ON public.{table} TO navigator_app")


def downgrade():
    op.drop_table("match_analyses", schema="public")
    op.drop_table("job_descriptions", schema="public")
    op.execute("ALTER TABLE public.documents DROP CONSTRAINT documents_owner_key")
