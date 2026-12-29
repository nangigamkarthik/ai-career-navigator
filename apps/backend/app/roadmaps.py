"""Deterministic, revision-checked study plans."""

from uuid import UUID

from pydantic import BaseModel, Field, StrictBool, field_validator

from app.career import PATHS, reviewed
from app.matching.schemas import missing, stale
from app.profile.schemas import Input

RESOURCES = {
    "backend": "https://fastapi.tiangolo.com/tutorial/",
    "analytics": "https://pandas.pydata.org/docs/getting_started/intro_tutorials/",
    "software": "https://dev.java/learn/",
    "full-stack": "https://react.dev/learn",
    "ml": "https://pytorch.org/tutorials/beginner/basics/intro.html",
    "gen-ai": "https://huggingface.co/learn/llm-course/chapter1/1",
    "data": "https://www.postgresql.org/docs/current/tutorial.html",
    "cloud": "https://docs.docker.com/get-started/",
    "devops": "https://kubernetes.io/docs/tutorials/kubernetes-basics/",
}

PRACTICE = {
    "Python": "Write a Python script that validates a CSV and reports malformed rows.",
    "REST APIs": "Design a REST API with a success case and a documented error response.",
    "PostgreSQL": "Create two PostgreSQL tables and test a foreign key violation.",
    "Unit testing": "Write unit tests for a normal input, a boundary and an error.",
    "Git": "Create a Git branch, make two commits and inspect their diff.",
    "SQL": "Write a SQL join and verify the row count by hand.",
    "Excel": "Create an Excel pivot table and reconcile it with its source totals.",
    "Data analysis": "Perform a data analysis that explains one outlier and one limitation.",
    "Pandas": "Use Pandas to clean duplicates and document how missing values changed.",
    "Power BI": "Build a Power BI chart with a filter and verify its totals.",
    "Java": "Implement a Java class with a constructor that rejects invalid input.",
    "Data structures": "Compare two data structures for fast membership checks.",
    "Algorithms": "Trace two sorting algorithms and count comparisons.",
    "TypeScript": "Model success and failure with a TypeScript discriminated union.",
    "React": "Build a React form with validation and a retry state.",
    "Node.js": "Write a Node.js HTTP handler and test its response codes.",
    "NumPy": "Normalize a NumPy matrix and check the result on a zero row.",
    "Machine learning": "Split a machine learning dataset and evaluate a baseline on unseen rows.",
    "PyTorch": "Run a PyTorch training step and inspect tensor shapes.",
    "FastAPI": "Build a FastAPI route with validated input and an invalid request test.",
    "Database design": "Sketch a database design with primary keys and a uniqueness constraint.",
    "Docker": "Package a small application with Docker and run it as a non-root user.",
    "Linux": "Use Linux tools to inspect a process and explain its file permissions.",
    "AWS": "Draw an AWS architecture and identify the minimum permissions for each component.",
    "Kubernetes": "Deploy a sample service on local Kubernetes and check its rollout.",
    "CI/CD": "Create a CI/CD check that stops a build on a failing test.",
}


class CreatePlan(Input):
    path_id: str
    snapshot_id: UUID

    @field_validator("path_id")
    @classmethod
    def known(cls, value):
        if value not in PATHS:
            raise ValueError("Unknown path")
        return value


class Progress(Input):
    completed: StrictBool
    revision: int = Field(strict=True, ge=1, le=2147483647)


class StudyTask(BaseModel):
    id: UUID
    label: str
    hours: int
    completed: bool
    resource_url: str | None


class PlanSummary(BaseModel):
    id: UUID
    title: str
    path_id: str
    snapshot_id: UUID
    number: int
    revision: int
    rubric: str
    estimated_hours: int
    remaining_hours: int
    total: int
    completed: int


class Roadmap(PlanSummary):
    tasks: list[StudyTask]


def exercises(path):
    return [(PRACTICE[g], 2, None) for g in path.gaps] + [
        (path.project, 6, RESOURCES[path.path_id])
    ]


SUMMARY = """SELECT r.id,r.path_id,r.title,r.snapshot_id,s.number,r.revision,r.rubric,
   sum(t.hours) AS estimated_hours, coalesce(sum(t.hours) FILTER(WHERE t.completed_at IS NULL),0) AS remaining_hours,
   count(*) AS total,count(t.completed_at) AS completed
   FROM public.learning_roadmaps r JOIN public.profile_snapshots s
   ON (s.owner_id,s.id)=(r.owner_id,r.snapshot_id)
   JOIN public.learning_tasks t ON (t.owner_id,t.roadmap_id)=(r.owner_id,r.id)
   WHERE r.owner_id=:owner"""
GROUP = " GROUP BY r.id,s.number ORDER BY r.created_at DESC,r.id"


async def library(store):
    return [PlanSummary.model_validate(r) for r in (await store.query(SUMMARY + GROUP)).mappings()]


async def read(store, id):
    # Keep counters and tasks on a single statement snapshot, including concurrent reads.
    rows = (
        await store.query(
            """SELECT r.id,r.path_id,r.title,r.snapshot_id,s.number,r.revision,r.rubric,
      t.id AS task_id,t.label,t.hours,t.resource_url,t.completed_at IS NOT NULL AS completed
      FROM public.learning_roadmaps r JOIN public.profile_snapshots s ON (s.owner_id,s.id)=(r.owner_id,r.snapshot_id)
      JOIN public.learning_tasks t ON (t.owner_id,t.roadmap_id)=(r.owner_id,r.id)
      WHERE r.owner_id=:owner AND r.id=:id ORDER BY t.position""",
            id=id,
        )
    ).all()
    if not rows:
        raise missing()
    r = rows[0]
    tasks = [
        StudyTask(
            id=t.task_id,
            label=t.label,
            hours=t.hours,
            resource_url=t.resource_url,
            completed=t.completed,
        )
        for t in rows
    ]
    return Roadmap(
        id=id,
        title=r.title,
        path_id=r.path_id,
        snapshot_id=r.snapshot_id,
        number=r.number,
        revision=r.revision,
        rubric=r.rubric,
        tasks=tasks,
        total=len(tasks),
        completed=sum(t.completed for t in tasks),
        estimated_hours=sum(t.hours for t in tasks),
        remaining_hours=sum(t.hours for t in tasks if not t.completed),
    )


async def create(store, data):
    report = await reviewed(store, data.snapshot_id, [data.path_id])
    path = report.paths[0]
    params = dict(snapshot=data.snapshot_id, path=path.path_id)
    id = (
        await store.query(
            """INSERT INTO public.learning_roadmaps(owner_id,snapshot_id,path_id,title,rubric)
        VALUES(:owner,:snapshot,:path,:title,:rubric)
        ON CONFLICT(owner_id,snapshot_id,path_id) DO NOTHING RETURNING id""",
            **params,
            title=path.title,
            rubric=report.rubric,
        )
    ).scalar_one_or_none()
    if not id:
        existing = (
            await store.query(
                """SELECT id FROM public.learning_roadmaps
          WHERE owner_id=:owner AND snapshot_id=:snapshot AND path_id=:path""",
                **params,
            )
        ).scalar_one()
        return await read(store, existing), False
    for index, (label, hours, url) in enumerate(exercises(path), 1):
        await store.query(
            """INSERT INTO public.learning_tasks(owner_id,roadmap_id,position,label,hours,resource_url)
         VALUES(:owner,:id,:position,:label,:hours,:url)""",
            id=id,
            position=index,
            label=label,
            hours=hours,
            url=url,
        )
    return await read(store, id), True


async def update(store, id, task_id, data):
    revision = (
        await store.query(
            """SELECT revision FROM public.learning_roadmaps
      WHERE owner_id=:owner AND id=:id FOR UPDATE""",
            id=id,
        )
    ).scalar_one_or_none()
    if revision is None:
        raise missing()
    if revision != data.revision:
        raise stale()
    changed = (
        await store.query(
            """UPDATE public.learning_tasks
      SET completed_at=CASE WHEN :done THEN coalesce(completed_at,now()) ELSE NULL END
      WHERE owner_id=:owner AND roadmap_id=:id AND id=:task RETURNING id""",
            id=id,
            task=task_id,
            done=data.completed,
        )
    ).scalar_one_or_none()
    if not changed:
        raise missing()
    await store.query(
        "UPDATE public.learning_roadmaps SET revision=revision+1 WHERE owner_id=:owner AND id=:id",
        id=id,
    )
    return await read(store, id)
