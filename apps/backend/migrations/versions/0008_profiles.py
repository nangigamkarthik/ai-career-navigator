"""Private career profiles, manually reviewed facts and a local skill catalog."""

from uuid import UUID

from alembic import op
from sqlalchemy import text

revision = "0008_profiles"
down_revision = "0007_erasure"

# Keep IDs stable across installations. Append new catalog entries, never renumber.
TECHNICAL = (
    "Python",
    "Java",
    "JavaScript",
    "TypeScript",
    "C",
    "C++",
    "C#",
    "Go",
    "Rust",
    "Kotlin",
    "Swift",
    "SQL",
    "PostgreSQL",
    "MySQL",
    "MongoDB",
    "Redis",
    "React",
    "Next.js",
    "Node.js",
    "HTML",
    "CSS",
    "Tailwind CSS",
    "FastAPI",
    "Django",
    "Flask",
    "Spring Boot",
    "REST APIs",
    "Git",
    "Docker",
    "Kubernetes",
    "Linux",
    "AWS",
    "Azure",
    "Google Cloud",
    "CI/CD",
    "Data structures",
    "Algorithms",
    "Machine learning",
    "Data analysis",
    "Pandas",
    "NumPy",
    "PyTorch",
    "TensorFlow",
    "Power BI",
    "Excel",
    "Figma",
    "Playwright",
    "pytest",
    "Unit testing",
    "Database design",
)
SOFT = (
    "Communication",
    "Teamwork",
    "Leadership",
    "Problem solving",
    "Time management",
    "Adaptability",
    "Mentoring",
    "Public speaking",
    "Collaboration",
    "Critical thinking",
)
ALIASES = {
    "JavaScript": ["js"],
    "TypeScript": ["ts"],
    "PostgreSQL": ["postgres"],
    "React": ["reactjs", "react.js"],
    "Node.js": ["nodejs"],
    "Machine learning": ["ml"],
    "AWS": ["amazon web services"],
    "Google Cloud": ["gcp"],
    "C#": ["c sharp"],
}


def upgrade() -> None:
    op.execute("""
        CREATE TABLE public.skills(
            id uuid PRIMARY KEY, canonical_name text UNIQUE NOT NULL,
            category text NOT NULL CHECK(category IN ('technical','soft')),
            aliases text[] NOT NULL
        )
    """)
    op.get_bind().execute(
        text("""
        INSERT INTO public.skills(id,canonical_name,category,aliases)
        VALUES (:id,:name,:category,cast(:aliases as text[]))
    """),
        [
            {
                "id": UUID(int=i),
                "name": name,
                "category": "technical" if name in TECHNICAL else "soft",
                "aliases": ALIASES.get(name, []),
            }
            for i, name in enumerate(TECHNICAL + SOFT, 1)
        ],
    )
    op.execute("GRANT SELECT ON public.skills TO navigator_app")
    op.execute("""
        CREATE TABLE public.profiles (
            owner_id uuid PRIMARY KEY REFERENCES public.users(id) ON DELETE CASCADE,
            id uuid NOT NULL UNIQUE DEFAULT gen_random_uuid(),
            revision integer NOT NULL CHECK (revision>0),
            snapshot_counter integer NOT NULL DEFAULT 0,
            basics jsonb NOT NULL CHECK(jsonb_typeof(basics)='object'),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("""
        CREATE TABLE public.profile_facts(
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            owner_id uuid NOT NULL REFERENCES public.profiles(owner_id) ON DELETE CASCADE,
            collection text NOT NULL CHECK(collection IN ('skills','projects','education',
                'experiences','certifications','achievements')),
            data jsonb NOT NULL CHECK(jsonb_typeof(data)='object'),
            skill_id uuid GENERATED ALWAYS AS ((data->>'skill_id')::uuid) STORED
                REFERENCES public.skills(id),
            CHECK((collection='skills')=(skill_id IS NOT NULL)),
            CHECK(collection<>'projects' OR (data->>'status') IN ('completed','ongoing','proposed')),
            revision integer NOT NULL CHECK(revision>0),
            created_at timestamptz NOT NULL DEFAULT now(), confirmed_at timestamptz,
            UNIQUE(owner_id,id), UNIQUE(owner_id,skill_id)
        )
    """)
    op.execute("CREATE INDEX facts_by_kind ON public.profile_facts(owner_id,collection,id)")
    op.execute("""
        CREATE TABLE public.profile_snapshots(
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            owner_id uuid NOT NULL REFERENCES public.profiles(owner_id) ON DELETE CASCADE,
            number integer NOT NULL CHECK(number>0),
            facts jsonb NOT NULL CHECK(jsonb_typeof(facts)='array'),
            created_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE(owner_id,number), UNIQUE(owner_id,id)
        )
    """)
    # Hold the live session through the operation, including across a concurrent logout.
    op.execute("""
        CREATE FUNCTION public.profile_scope(uuid,uuid) RETURNS boolean
        LANGUAGE plpgsql STRICT SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
        BEGIN
            PERFORM FROM public.sessions WHERE owner_id=$2 AND id=$1 AND revoked_at IS NULL
                AND expires_at>now() FOR SHARE;
            IF NOT FOUND OR public.session_email($1,$2) IS NULL THEN RETURN false; END IF;
            PERFORM set_config('navigator.owner',$2::text,true);
            PERFORM set_config('navigator.sid',$1::text,true);
            RETURN true;
        END $$
    """)
    op.execute("REVOKE ALL ON FUNCTION public.profile_scope(uuid,uuid) FROM PUBLIC")
    op.execute("GRANT EXECUTE ON FUNCTION public.profile_scope(uuid,uuid) TO navigator_app")
    for table, permissions in (
        ("profiles", "SELECT,INSERT,UPDATE"),
        ("profile_facts", "SELECT,INSERT,UPDATE,DELETE"),
        ("profile_snapshots", "SELECT,INSERT,DELETE"),
    ):
        op.execute(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE public.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"""
            CREATE POLICY private ON public.{table} TO navigator_app USING (
                owner_id=nullif(current_setting('navigator.owner',true),'')::uuid
                AND public.session_email(
                    nullif(current_setting('navigator.sid',true),'')::uuid,owner_id
                ) IS NOT NULL
            )
        """)
        op.execute(f"GRANT {permissions} ON public.{table} TO navigator_app")


def downgrade() -> None:
    for table in ("profile_snapshots", "profile_facts", "profiles", "skills"):
        op.drop_table(table, schema="public")
    op.execute("DROP FUNCTION public.profile_scope(uuid,uuid)")
