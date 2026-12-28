"""Approved resume snapshots and temporary PDF jobs."""

from alembic import op

revision = "0012_versions"
down_revision = "0011_tailoring"

functions = ("claim_pdf()", "finish_pdf(uuid,uuid,uuid,bytea)")


def upgrade():
    op.execute("ALTER TABLE public.change_sets ADD UNIQUE(owner_id,id,match_id)")
    op.execute("""CREATE TABLE public.resume_versions(
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), owner_id uuid NOT NULL, draft_id uuid NOT NULL UNIQUE,
      match_id uuid NOT NULL, number integer NOT NULL CHECK(number>0), name text NOT NULL,
      sections jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT now(),
      UNIQUE(owner_id,id), UNIQUE(owner_id,match_id,number),
      FOREIGN KEY(owner_id,draft_id,match_id) REFERENCES public.change_sets(owner_id,id,match_id) ON DELETE CASCADE)""")
    op.execute("""CREATE TABLE public.pdf_jobs(
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), owner_id uuid NOT NULL, version_id uuid NOT NULL,
      key_hash bytea NOT NULL, UNIQUE(owner_id,key_hash),
      created_at timestamptz NOT NULL DEFAULT now(), expires_at timestamptz NOT NULL DEFAULT now()+interval '15 minutes',
      lease uuid, until_at timestamptz, failed boolean NOT NULL DEFAULT false, content bytea CHECK(length(content)<=524288),
      FOREIGN KEY(owner_id,version_id) REFERENCES public.resume_versions(owner_id,id) ON DELETE CASCADE)""")
    op.execute("CREATE INDEX pdf_expiry ON public.pdf_jobs(expires_at)")
    for table in ("resume_versions", "pdf_jobs"):
        op.execute(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE public.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY manage ON public.{table} TO navigator_migrate USING(true)")
        op.execute(f"""CREATE POLICY private ON public.{table} TO navigator_app USING(
        owner_id=nullif(current_setting('navigator.owner',true),'')::uuid AND
        public.session_email(nullif(current_setting('navigator.sid',true),'')::uuid,owner_id) IS NOT NULL)""")
    op.execute(
        "GRANT SELECT,INSERT(owner_id,draft_id,match_id,number,name,sections) ON public.resume_versions TO navigator_app"
    )
    op.execute(
        "GRANT SELECT,INSERT(owner_id,version_id,key_hash) ON public.pdf_jobs TO navigator_app"
    )
    op.execute("""CREATE FUNCTION public.claim_pdf() RETURNS TABLE(id uuid, owner_id uuid, lease uuid,name text,sections jsonb)
      LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
      DELETE FROM public.pdf_jobs WHERE expires_at<=now();
      WITH next AS (SELECT j.id FROM public.pdf_jobs j JOIN public.users u ON u.id=j.owner_id
      WHERE u.state='active' AND NOT j.failed AND j.content IS NULL AND (j.lease IS NULL OR j.until_at<now())
      ORDER BY j.created_at LIMIT 1 FOR UPDATE OF j SKIP LOCKED)
      UPDATE public.pdf_jobs j SET lease=gen_random_uuid(), until_at=now()+interval '30 seconds'
      FROM next n, public.resume_versions v WHERE j.id=n.id AND (j.owner_id,j.version_id)=(v.owner_id,v.id)
      RETURNING j.id,j.owner_id,j.lease,v.name,v.sections
      $$""")
    op.execute("""CREATE FUNCTION public.finish_pdf(uuid,uuid,uuid,bytea)
      RETURNS void LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
      UPDATE public.pdf_jobs SET content=$4, failed=($4 IS NULL),lease=null,until_at=null
      WHERE id=$1 AND owner_id=$2 AND lease=$3 AND until_at>clock_timestamp() AND expires_at>clock_timestamp()
      $$""")
    for name in functions:
        op.execute(f"REVOKE ALL ON FUNCTION public.{name} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION public.{name} TO navigator_worker")


def downgrade():
    for name in reversed(functions):
        op.execute(f"DROP FUNCTION public.{name}")
    op.drop_table("pdf_jobs", schema="public")
    op.drop_table("resume_versions", schema="public")
    op.execute(
        "ALTER TABLE public.change_sets DROP CONSTRAINT change_sets_owner_id_id_match_id_key"
    )
