"""Keep the tracker when an approved resume is removed."""

from alembic import op

revision = "0016_resume_link"
down_revision = "0015_details"


def upgrade():
    op.execute("""ALTER TABLE public.job_applications ADD COLUMN version_id uuid,
      ADD CONSTRAINT application_resume_fk FOREIGN KEY(owner_id,version_id)
      REFERENCES public.resume_versions(owner_id,id) ON DELETE SET NULL (version_id)""")
    op.execute("GRANT UPDATE(version_id) ON public.job_applications TO navigator_app")
    op.execute("""CREATE INDEX application_resume_lookup ON public.job_applications(owner_id,version_id)
      WHERE version_id IS NOT NULL""")
    # An FK-triggered removal has no client to advance the revision.
    op.execute("""CREATE FUNCTION public.bump_detached_application() RETURNS trigger
      LANGUAGE plpgsql SET search_path=pg_catalog,pg_temp AS $$
      BEGIN
        NEW.revision := OLD.revision + 1;
        RETURN NEW;
      END $$""")
    op.execute("REVOKE ALL ON FUNCTION public.bump_detached_application() FROM PUBLIC")
    op.execute("""CREATE TRIGGER detached_application BEFORE UPDATE OF version_id
      ON public.job_applications FOR EACH ROW
      WHEN (OLD.version_id IS NOT NULL AND NEW.version_id IS NULL AND OLD.revision=NEW.revision)
      EXECUTE FUNCTION public.bump_detached_application()""")


def downgrade():
    op.execute("DROP TRIGGER detached_application ON public.job_applications")
    op.execute("DROP FUNCTION public.bump_detached_application()")
    op.execute("ALTER TABLE public.job_applications DROP COLUMN version_id")
