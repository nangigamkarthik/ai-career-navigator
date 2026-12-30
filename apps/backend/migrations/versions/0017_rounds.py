"""Private scheduled interview rounds."""

from alembic import op

revision = "0017_rounds"
down_revision = "0016_resume_link"


def upgrade():
    op.execute("""CREATE TABLE public.interview_rounds(
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
      owner_id uuid NOT NULL, application_id uuid NOT NULL,
      title varchar(120) NOT NULL CHECK(length(trim(title))>0),
      mode text NOT NULL CHECK(mode IN ('video','phone','in_person')),
      starts_at timestamptz NOT NULL,
      state text NOT NULL CHECK(state IN ('scheduled','completed','cancelled')),
      notes varchar(4000),
      FOREIGN KEY(owner_id,application_id) REFERENCES public.job_applications(owner_id,id) ON DELETE CASCADE)""")
    op.execute(
        "CREATE INDEX interview_schedule ON public.interview_rounds(owner_id,application_id,starts_at,id)"
    )
    op.execute("ALTER TABLE public.interview_rounds ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE public.interview_rounds FORCE ROW LEVEL SECURITY")
    op.execute("CREATE POLICY manage ON public.interview_rounds TO navigator_migrate USING(true)")
    op.execute("""CREATE POLICY private ON public.interview_rounds TO navigator_app USING(
      owner_id=nullif(current_setting('navigator.owner',true),'')::uuid AND
      public.session_email(nullif(current_setting('navigator.sid',true),'')::uuid,owner_id) IS NOT NULL)""")
    op.execute("""GRANT SELECT, DELETE, INSERT(owner_id,application_id,title,mode,starts_at,state,notes),
      UPDATE(title,mode,starts_at,state,notes) ON public.interview_rounds TO navigator_app""")


def downgrade():
    op.drop_table("interview_rounds", schema="public")
