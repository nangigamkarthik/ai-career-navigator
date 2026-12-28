"""Durable, private proposal review."""

from alembic import op

revision = "0011_tailoring"
down_revision = "0010_matching"


def upgrade():
    op.execute(
        "ALTER TABLE public.match_analyses ADD CONSTRAINT match_owner_key UNIQUE(owner_id,id)"
    )
    op.execute("""
      CREATE TABLE public.change_sets(
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),owner_id uuid NOT NULL,match_id uuid NOT NULL,
        FOREIGN KEY(owner_id,match_id) REFERENCES public.match_analyses(owner_id,id) ON DELETE CASCADE,
        key_hash bytea NOT NULL, UNIQUE(owner_id,key_hash),
        mode text NOT NULL CHECK(mode IN ('rules','local')),prompt_version text NOT NULL,
        items jsonb NOT NULL, changes jsonb NOT NULL, decisions jsonb NOT NULL DEFAULT '{}',
        revision integer NOT NULL DEFAULT 1 CHECK(revision>0),
        created_at timestamptz NOT NULL DEFAULT now(),lease uuid,until_at timestamptz,
        ranking jsonb,used text CHECK(used IN ('rules','local')), warning text
      )
    """)
    op.execute(
        "CREATE INDEX change_history ON public.change_sets(owner_id,match_id,created_at DESC)"
    )
    op.execute("CREATE INDEX change_queue ON public.change_sets(created_at) WHERE ranking IS NULL")
    op.execute("ALTER TABLE public.change_sets ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE public.change_sets FORCE ROW LEVEL SECURITY")
    op.execute("CREATE POLICY manage ON public.change_sets TO navigator_migrate USING(true)")
    op.execute("""CREATE POLICY private ON public.change_sets TO navigator_app USING(
        owner_id=nullif(current_setting('navigator.owner',true),'')::uuid AND
        public.session_email(nullif(current_setting('navigator.sid',true),'')::uuid,owner_id) IS NOT NULL)""")
    op.execute("""GRANT SELECT,INSERT(owner_id,match_id,key_hash,mode,prompt_version,items,changes),
        UPDATE(decisions,revision) ON public.change_sets TO navigator_app""")
    op.execute("""
        CREATE FUNCTION public.claim_tailoring()
        RETURNS TABLE(id uuid,owner_id uuid,lease uuid,mode text,items jsonb)
        LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
        WITH next AS (
          SELECT c.id FROM public.change_sets c JOIN public.users u ON c.owner_id=u.id
          WHERE u.state='active' AND c.ranking IS NULL AND (c.lease IS NULL OR c.until_at<now())
          ORDER BY c.created_at LIMIT 1 FOR UPDATE OF c SKIP LOCKED
        )
        UPDATE public.change_sets c SET lease=gen_random_uuid(),until_at=now()+interval '30 seconds'
        FROM next n WHERE c.id=n.id RETURNING c.id,c.owner_id,c.lease,c.mode,c.items
        $$
    """)
    op.execute("""
        CREATE FUNCTION public.finish_tailoring(uuid,uuid,uuid,jsonb,text,text)
        RETURNS void LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
        UPDATE public.change_sets SET ranking=$4,used=$5,warning=$6,lease=null,until_at=null
        WHERE id=$1 AND owner_id=$2 AND lease=$3 AND until_at>clock_timestamp() AND ranking IS NULL
        $$
    """)
    for name in ("claim_tailoring()", "finish_tailoring(uuid,uuid,uuid,jsonb,text,text)"):
        op.execute(f"REVOKE ALL ON FUNCTION public.{name} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION public.{name} TO navigator_worker")


def downgrade():
    op.execute("DROP FUNCTION public.finish_tailoring(uuid,uuid,uuid,jsonb,text,text)")
    op.execute("DROP FUNCTION public.claim_tailoring()")
    op.drop_table("change_sets", schema="public")
    op.execute("ALTER TABLE public.match_analyses DROP CONSTRAINT match_owner_key")
