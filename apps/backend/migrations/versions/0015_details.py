"""Optional private tracker details."""

from alembic import op

revision = "0015_details"
down_revision = "0014_tracker"


def upgrade():
    op.execute("""ALTER TABLE public.job_applications
        ADD COLUMN recruiter varchar(240),
        ADD COLUMN notes varchar(4000),
        ADD COLUMN applied_on date,
        ADD COLUMN follow_up_at timestamptz""")
    op.execute(
        "GRANT UPDATE(recruiter,notes,applied_on,follow_up_at) ON public.job_applications TO navigator_app"
    )


def downgrade():
    op.execute("""ALTER TABLE public.job_applications
        DROP COLUMN recruiter, DROP COLUMN notes, DROP COLUMN applied_on, DROP COLUMN follow_up_at""")
