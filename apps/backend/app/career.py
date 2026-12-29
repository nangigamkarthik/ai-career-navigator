"""Versioned study rubrics. Only explicitly confirmed catalog skills count."""

from uuid import UUID

from pydantic import BaseModel, model_validator

from app.matching.schemas import missing, stale
from app.profile.schemas import Input


class PathSpec(BaseModel):
    path_id: str
    title: str
    skills: list[str]
    project: str


def path(slug, title, skills, project):
    return PathSpec(path_id=slug, title=title, skills=skills.split("|"), project=project)


PATHS = {
    p.path_id: p
    for p in (
        path(
            "backend",
            "Backend development",
            "Python|REST APIs|PostgreSQL|Unit testing|Git",
            "Build a library API with loan transactions and tests for double bookings.",
        ),
        path(
            "analytics",
            "Data analytics",
            "SQL|Excel|Data analysis|Pandas|Power BI",
            "Clean a synthetic sales dataset and explain a dashboard total with a SQL query.",
        ),
        path(
            "software",
            "Software engineering",
            "Java|Data structures|Algorithms|Git|Unit testing",
            "Build a task scheduler with a priority queue and test conflicting deadlines.",
        ),
        path(
            "full-stack",
            "Full-stack development",
            "TypeScript|React|Node.js|REST APIs|PostgreSQL",
            "Build a study planner with saved tasks, accessible forms and an API.",
        ),
        path(
            "ml",
            "Machine learning",
            "Python|NumPy|Pandas|Machine learning|PyTorch",
            "Compare a classifier with a simple baseline on a held-out synthetic dataset.",
        ),
        path(
            "gen-ai",
            "Generative AI",
            "Python|Machine learning|PyTorch|REST APIs|FastAPI",
            "Build a local question-answering demo with citations and test unsupported questions.",
        ),
        path(
            "data",
            "Data engineering",
            "Python|SQL|PostgreSQL|Database design|Docker",
            "Load events into a reporting database and prove a repeated import creates no duplicates.",
        ),
        path(
            "cloud",
            "Cloud engineering",
            "Linux|AWS|Docker|Python|Git",
            "Run a service locally and sketch its network, permissions and storage for AWS.",
        ),
        path(
            "devops",
            "DevOps",
            "Linux|Docker|Kubernetes|CI/CD|Git",
            "Automate a container build and rehearse a rollback on a local cluster.",
        ),
    )
}


class PathOptions(BaseModel):
    paths: list[PathSpec]
    snapshot_id: UUID | None
    number: int | None


class PathSelection(Input):
    snapshot_id: UUID
    path_ids: tuple[str, str]

    @model_validator(mode="after")
    def valid_paths(self):
        if len(set(self.path_ids)) != 2 or any(k not in PATHS for k in self.path_ids):
            raise ValueError("Choose two distinct career paths")
        return self


class SkillSupport(BaseModel):
    name: str
    fact_id: UUID | None


class PathCoverage(PathSpec):
    evidence: list[SkillSupport]
    gaps: list[str]
    estimate: int | None


class PathComparison(BaseModel):
    rubric: str = "starter-v1"
    number: int
    paths: list[PathCoverage]


def compare(selection, snapshot, current, catalog):
    return coverage(selection.path_ids, snapshot, current, catalog)


def coverage(path_ids, snapshot, current, catalog):
    confirmed = {
        str(f.id): f.data.skill_id for f in current if f.collection == "skills" and f.confirmed_at
    }
    names = {str(row["id"]): row["canonical_name"] for row in catalog}
    reviewed = {}
    for fact in snapshot.facts:
        if fact["collection"] != "skills":
            continue
        skill = fact["data"]["skill_id"]
        if (
            not fact.get("confirmed_at")
            or str(confirmed.get(fact["id"])) != skill
            or skill not in names
        ):
            raise stale()
        reviewed[names[skill]] = fact["id"]
    results = []
    for slug in path_ids:
        spec = PATHS[slug]
        evidence = [SkillSupport(name=s, fact_id=reviewed.get(s)) for s in spec.skills]
        gaps = [s.name for s in evidence if s.fact_id is None]
        results.append(
            PathCoverage(
                **spec.model_dump(),
                evidence=evidence,
                gaps=gaps,
                estimate=round(100 * (len(evidence) - len(gaps)) / len(evidence))
                if reviewed
                else None,
            )
        )
    return PathComparison(number=snapshot.number, paths=results)


async def careers(service, token, selection=None):
    async with service.scoped(token) as store:
        if selection is None:
            snap = await store.latest_snapshot()
            return PathOptions(
                paths=list(PATHS.values()),
                snapshot_id=snap.id if snap else None,
                number=snap.number if snap else None,
            )
        return await reviewed(store, selection.snapshot_id, selection.path_ids)


async def reviewed(store, snapshot_id, path_ids):
    profile = await store.read()
    if not await store.owns_snapshot(snapshot_id):
        raise missing()
    snap = await store.latest_snapshot()
    if not snap or snap.id != snapshot_id:
        raise stale()
    return coverage(path_ids, snap, profile.facts, await store.catalog())
