"""A tracked job and its private event log."""

from alembic import op

revision = "0014_tracker"
down_revision = "0013_roadmaps"


def upgrade():
    op.execute(
        "ALTER TABLE public.job_descriptions ADD CONSTRAINT tracked_job_key UNIQUE(owner_id,id,series_id)"
    )
    op.execute("""CREATE TABLE public.job_applications(
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
      owner_id uuid NOT NULL, job_id uuid NOT NULL, series_id uuid NOT NULL,
      revision integer NOT NULL DEFAULT 1 CHECK(revision>0),
      UNIQUE(owner_id,id), UNIQUE(owner_id,series_id),
      FOREIGN KEY(owner_id,job_id,series_id) REFERENCES public.job_descriptions(owner_id,id,series_id) ON DELETE CASCADE)""")
    op.execute("""CREATE TABLE public.application_events(
      owner_id uuid NOT NULL, application_id uuid NOT NULL,
      revision integer NOT NULL CHECK(revision>0),
      status text NOT NULL CHECK(status IN ('saved','applied','interview','offer','rejected','withdrawn')),
      occurred_at timestamptz NOT NULL DEFAULT clock_timestamp(),
      PRIMARY KEY(owner_id,application_id,revision),
      FOREIGN KEY(owner_id,application_id) REFERENCES public.job_applications(owner_id,id) ON DELETE CASCADE)""")
    for table, rights in (
        ("job_applications", "SELECT, INSERT(owner_id,job_id,series_id), UPDATE(revision), DELETE"),
        ("application_events", "SELECT, INSERT(owner_id,application_id,revision,status)"),
    ):
        op.execute(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE public.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY manage ON public.{table} TO navigator_migrate USING(true)")
        op.execute(f"""CREATE POLICY private ON public.{table} TO navigator_app USING(
          owner_id=nullif(current_setting('navigator.owner',true),'')::uuid AND
          public.session_email(nullif(current_setting('navigator.sid',true),'')::uuid,owner_id) IS NOT NULL)""")
        op.execute(f"GRANT {rights} ON public.{table} TO navigator_app")


def downgrade():
    op.drop_table("application_events", schema="public")
    op.drop_table("job_applications", schema="public")
    op.execute("ALTER TABLE public.job_descriptions DROP CONSTRAINT tracked_job_key")
