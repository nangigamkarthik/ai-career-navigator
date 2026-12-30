"""Owner-scoped tracking of manually reported application progress."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.matching.schemas import missing, stale
from app.matching.service import latest
from app.profile.schemas import Input

Status = Literal["saved", "applied", "interview", "offer", "rejected", "withdrawn"]
NEXT: dict[Status, list[Status]] = {
    "saved": ["applied", "withdrawn"],
    "applied": ["interview", "offer", "rejected", "withdrawn"],
    "interview": ["offer", "rejected", "withdrawn"],
    "offer": ["withdrawn", "rejected"],
    "withdrawn": [],
    "rejected": [],
}


class Track(Input):
    job_id: UUID


class Transition(Input):
    revision: int = Field(strict=True, ge=1, le=2147483647)
    status: Status


class Event(BaseModel):
    revision: int
    status: Status
    occurred_at: datetime


class Application(BaseModel):
    id: UUID
    job_id: UUID
    title: str
    company: str | None
    number: int
    revision: int
    status: Status
    allowed: list[Status]
    history: list[Event]


def validate_change(current, change):
    if change.revision != current.revision or change.status not in NEXT[current.status]:
        raise stale()


async def listing(store, id=None):
    sql = """SELECT a.id,a.job_id,j.title,j.company,j.number,a.revision,e.revision AS step,e.status,e.occurred_at
      FROM public.job_applications a
      JOIN public.job_descriptions j ON (j.owner_id,j.id)=(a.owner_id,a.job_id)
      JOIN public.application_events e ON (e.owner_id,e.application_id)=(a.owner_id,a.id)
      WHERE a.owner_id=:owner"""
    if id is not None:
        sql += " AND a.id=:id"
    rows = (await store.query(sql + " ORDER BY a.id,e.revision DESC", id=id)).all()
    result = {}
    for row in rows:
        if row.id not in result:
            result[row.id] = Application(
                id=row.id,
                job_id=row.job_id,
                title=row.title,
                company=row.company,
                number=row.number,
                revision=row.revision,
                status=row.status,
                allowed=NEXT[row.status],
                history=[],
            )
        result[row.id].history.append(
            Event(revision=row.step, status=row.status, occurred_at=row.occurred_at)
        )
    return sorted(result.values(), key=lambda a: a.history[0].occurred_at, reverse=True)


async def read(store, id):
    rows = await listing(store, id)
    if not rows:
        raise missing()
    return rows[0]


async def record(store, id, revision, status):
    await store.query(
        """INSERT INTO public.application_events(owner_id,application_id,revision,status)
       VALUES(:owner,:id,:revision,:status)""",
        id=id,
        revision=revision,
        status=status,
    )


async def create(store, data):
    job = await latest(store, data.job_id)
    if not job["confirmed"]:
        raise stale()
    series = job["series_id"]
    id = (
        await store.query(
            """INSERT INTO public.job_applications(owner_id,job_id,series_id)
      VALUES(:owner,:job,:series) ON CONFLICT(owner_id,series_id) DO NOTHING RETURNING id""",
            job=data.job_id,
            series=series,
        )
    ).scalar_one_or_none()
    if id is None:
        existing = (
            await store.query(
                """SELECT id FROM public.job_applications
            WHERE owner_id=:owner AND series_id=:series""",
                series=series,
            )
        ).scalar_one_or_none()
        if not existing:
            raise stale()
        return await read(store, existing), False
    await record(store, id, 1, "saved")
    return await read(store, id), True


async def advance(store, id, change):
    current = await read(store, id)
    validate_change(current, change)
    # Only one concurrent writer can advance the same revision.
    revision = (
        await store.query(
            """UPDATE public.job_applications SET revision=revision+1
        WHERE owner_id=:owner AND id=:id AND revision=:expected RETURNING revision""",
            id=id,
            expected=change.revision,
        )
    ).scalar_one_or_none()
    if not revision:
        raise stale()
    await record(store, id, revision, change.status)
    return await read(store, id)


async def remove(store, id, revision):
    current = await read(store, id)
    if current.revision != revision:
        raise stale()
    if not (
        await store.query(
            """DELETE FROM public.job_applications
        WHERE owner_id=:owner AND id=:id AND revision=:expected RETURNING id""",
            id=id,
            expected=revision,
        )
    ).scalar_one_or_none():
        raise stale()
