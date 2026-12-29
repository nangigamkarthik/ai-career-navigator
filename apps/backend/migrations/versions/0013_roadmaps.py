"""Private saved roadmaps and task progress."""

from alembic import op

revision = "0013_roadmaps"
down_revision = "0012_versions"


def upgrade():
    op.execute("""CREATE TABLE public.learning_roadmaps(
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),owner_id uuid NOT NULL,
        snapshot_id uuid NOT NULL,path_id text NOT NULL,title text NOT NULL,rubric text NOT NULL,
        revision integer NOT NULL DEFAULT 1 CHECK(revision>0),
        created_at timestamptz NOT NULL DEFAULT now(),
        UNIQUE(owner_id,id), UNIQUE(owner_id,snapshot_id,path_id),
        FOREIGN KEY(owner_id,snapshot_id) REFERENCES public.profile_snapshots(owner_id,id) ON DELETE CASCADE)""")
    op.execute("""CREATE TABLE public.learning_tasks(
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),owner_id uuid NOT NULL, roadmap_id uuid NOT NULL,
        position integer NOT NULL CHECK(position>=1), label text NOT NULL,
        hours integer NOT NULL CHECK(hours>0),resource_url text,completed_at timestamptz,
        UNIQUE(owner_id,roadmap_id,position),
        FOREIGN KEY(owner_id,roadmap_id) REFERENCES public.learning_roadmaps(owner_id,id) ON DELETE CASCADE)""")
    for table, columns, mutable in (
        ("learning_roadmaps", "owner_id,snapshot_id,path_id,title,rubric", "revision"),
        ("learning_tasks", "owner_id,roadmap_id,position,label,hours,resource_url", "completed_at"),
    ):
        op.execute(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE public.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY manage ON public.{table} TO navigator_migrate USING(true)")
        op.execute(f"""CREATE POLICY private ON public.{table} TO navigator_app USING(
          owner_id=nullif(current_setting('navigator.owner',true),'')::uuid AND
          public.session_email(nullif(current_setting('navigator.sid',true),'')::uuid,owner_id) IS NOT NULL)""")
        op.execute(
            f"GRANT SELECT, INSERT({columns}), UPDATE({mutable}) ON public.{table} TO navigator_app"
        )


def downgrade():
    op.drop_table("learning_tasks", schema="public")
    op.drop_table("learning_roadmaps", schema="public")
