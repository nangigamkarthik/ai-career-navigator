"""Owner-scoped original, parse job and review draft share one lifecycle."""

from alembic import op

revision = "0009_documents"
down_revision = "0008_profiles"


def upgrade():
    op.execute("""
        CREATE TABLE public.documents(
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            owner_id uuid NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
            key_hash bytea NOT NULL, sha256 bytea NOT NULL,
            format text NOT NULL CHECK(format IN ('pdf','docx')),
            content bytea CHECK(octet_length(content) BETWEEN 1 AND 5242880),
            state text NOT NULL DEFAULT 'queued' CHECK(state IN ('queued','running','succeeded','failed')),
            attempts integer NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 3),
            lease uuid, available_at timestamptz NOT NULL DEFAULT now(),
            created_at timestamptz NOT NULL DEFAULT now(),
            revision integer NOT NULL DEFAULT 1 CHECK(revision>0),
            error_code text CHECK(error_code IN ('invalid_document','parser_unavailable')),
            result jsonb, corrections jsonb,
            CHECK((state='running')=(lease IS NOT NULL)),
            CHECK((state='succeeded')=(result IS NOT NULL)),
            CHECK((state='failed')=(content IS NULL)),
            CHECK((state='failed')=(error_code IS NOT NULL)),
            UNIQUE(owner_id,key_hash)
        )
    """)
    op.execute("""CREATE INDEX document_queue ON public.documents(available_at,id)
                  WHERE state IN ('queued','running')""")
    op.execute("ALTER TABLE public.documents ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE public.documents FORCE ROW LEVEL SECURITY")
    op.execute("CREATE POLICY manage ON public.documents TO navigator_migrate USING (true)")
    op.execute("""
        CREATE POLICY private ON public.documents TO navigator_app USING(
            owner_id=nullif(current_setting('navigator.owner',true),'')::uuid AND
            public.session_email(nullif(current_setting('navigator.sid',true),'')::uuid,owner_id) IS NOT NULL
        )
    """)
    op.execute("""
        GRANT SELECT(id,owner_id,format,state,key_hash,sha256,created_at,revision,error_code,result,corrections),
              INSERT(owner_id,key_hash,sha256,format,content),UPDATE(corrections,revision),DELETE
        ON public.documents TO navigator_app
    """)
    op.execute("""
        CREATE FUNCTION public.claim_document()
        RETURNS TABLE(id uuid,owner_id uuid,lease uuid,content bytea)
        LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
        BEGIN
            UPDATE public.documents d SET state='failed',lease=null,content=null,
                error_code='parser_unavailable',revision=d.revision+1
            WHERE d.state IN ('queued','running') AND d.available_at<=now()
                AND (d.attempts>=3 OR d.created_at<now()-interval '24 hours');
            RETURN QUERY WITH candidate AS (
                SELECT d.id FROM public.documents d JOIN public.users u ON u.id=d.owner_id
                WHERE u.state='active' AND d.state IN ('queued','running') AND d.available_at<=now()
                  AND d.attempts<3
                ORDER BY d.available_at,d.id LIMIT 1 FOR UPDATE OF d SKIP LOCKED
            )
            UPDATE public.documents d SET state='running',lease=gen_random_uuid(),
                attempts=d.attempts+1,available_at=now()+interval '30 seconds'
            FROM candidate c WHERE c.id=d.id RETURNING d.id,d.owner_id,d.lease,d.content;
        END $$
    """)
    op.execute("""
        CREATE FUNCTION public.finish_document(uuid,uuid,uuid,text,jsonb) RETURNS boolean
        LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
        BEGIN
            IF $4='parser_unavailable' THEN
                UPDATE public.documents SET state='queued',lease=null,
                    available_at=now()+attempts*interval '2 seconds'
                WHERE id=$1 AND owner_id=$2 AND state='running' AND lease=$3
                  AND available_at>clock_timestamp() AND attempts<3;
                IF FOUND THEN RETURN true; END IF;
            END IF;
            UPDATE public.documents SET state=CASE WHEN $4 IS NULL THEN 'succeeded' ELSE 'failed' END,
                error_code=$4, result=$5,lease=null,revision=revision+1,
                content=CASE WHEN $4 IS NULL THEN content ELSE null END
            WHERE id=$1 AND owner_id=$2 AND state='running' AND lease=$3 AND available_at>clock_timestamp()
                AND EXISTS(SELECT FROM public.users WHERE id=$2 AND state='active');
            RETURN FOUND;
        END $$
    """)
    for name in ("claim_document()", "finish_document(uuid,uuid,uuid,text,jsonb)"):
        op.execute(f"REVOKE ALL ON FUNCTION public.{name} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION public.{name} TO navigator_worker")


def downgrade():
    op.execute("DROP FUNCTION public.finish_document(uuid,uuid,uuid,text,jsonb)")
    op.execute("DROP FUNCTION public.claim_document()")
    op.drop_table("documents", schema="public")
