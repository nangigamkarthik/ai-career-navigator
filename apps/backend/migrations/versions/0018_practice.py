"""Private, bounded mock interviews."""

from alembic import op

revision = "0018_practice"
down_revision = "0017_rounds"


def upgrade():
    op.execute("""CREATE TABLE public.interview_sessions(
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        owner_id uuid NOT NULL,job_id uuid NOT NULL,
        category text NOT NULL CHECK(category IN ('mixed','technical','behavioral','hr','project')),
        difficulty text NOT NULL CHECK(difficulty IN ('easy','medium','hard')),
        rubric text NOT NULL,questions jsonb NOT NULL CHECK(jsonb_typeof(questions)='array' AND jsonb_array_length(questions) BETWEEN 1 AND 4),
        revision integer NOT NULL DEFAULT 1 CHECK(revision BETWEEN 1 AND jsonb_array_length(questions)+1),
        created_at timestamptz NOT NULL DEFAULT now(),ended_at timestamptz,
        FOREIGN KEY(owner_id,job_id) REFERENCES public.job_descriptions(owner_id,id) ON DELETE CASCADE)""")
    op.execute(
        "CREATE INDEX practice_history ON public.interview_sessions(owner_id,created_at DESC,id)"
    )
    op.execute("ALTER TABLE public.interview_sessions ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE public.interview_sessions FORCE ROW LEVEL SECURITY")
    op.execute("CREATE POLICY manage ON public.interview_sessions TO navigator_migrate USING(true)")
    op.execute("""CREATE POLICY private ON public.interview_sessions TO navigator_app USING(
        owner_id=nullif(current_setting('navigator.owner',true),'')::uuid AND
        public.session_email(nullif(current_setting('navigator.sid',true),'')::uuid,owner_id) IS NOT NULL)""")
    op.execute("""GRANT SELECT,DELETE,INSERT(owner_id,job_id,category,difficulty,rubric,questions),
        UPDATE(questions,revision,ended_at) ON public.interview_sessions TO navigator_app""")


def downgrade():
    op.drop_table("interview_sessions", schema="public")
