"""Owner-scoped tracking of manually reported application progress."""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, Field, field_validator
from sqlalchemy.exc import IntegrityError

from app.matching.schemas import missing, stale
from app.matching.service import latest
from app.profile.schemas import Input
from app.rounds import InterviewRound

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


class Details(Input):
    revision: int = Field(strict=True, ge=1, le=2147483647)
    recruiter: str | None = Field(max_length=240, min_length=1)
    notes: str | None = Field(max_length=4000, min_length=1)
    applied_on: date | None
    follow_up_at: AwareDatetime | None

    @field_validator("applied_on", mode="before")
    @classmethod
    def calendar_day(cls, value):
        if value is not None and (not isinstance(value, str) or len(value) != 10):
            raise ValueError("Use a calendar date")
        return value

    @field_validator("applied_on", "follow_up_at", mode="before")
    @classmethod
    def iso_text(cls, value):
        if value is not None and (
            not isinstance(value, str) or value[4:5] != "-" or value[7:8] != "-"
        ):
            raise ValueError("Use ISO dates")
        return value


class Event(BaseModel):
    revision: int
    status: Status
    occurred_at: datetime


class ResumeLink(Input):
    revision: int = Field(strict=True, ge=1, le=2147483647)
    version_id: UUID | None


class ApprovedChoice(BaseModel):
    id: UUID
    match_id: UUID
    number: int
    created_at: datetime


class Application(BaseModel):
    rounds: list[InterviewRound]
    resume_version: ApprovedChoice | None
    recruiter: str | None
    notes: str | None
    applied_on: date | None
    follow_up_at: datetime | None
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
    # Aggregate child collections separately to avoid multiplying events by rounds.
    sql = """SELECT a.id,a.job_id,j.title,j.company,j.number,a.revision,
      (SELECT jsonb_agg(jsonb_build_object('revision',e.revision,'status',e.status,
          'occurred_at',e.occurred_at) ORDER BY e.revision DESC)
       FROM public.application_events e WHERE e.owner_id=:owner AND e.application_id=a.id) AS history,
      a.recruiter,a.notes,a.applied_on,a.follow_up_at,
      v.id AS version_id,v.number AS version_number,v.match_id,v.created_at AS approved_at,
      (SELECT jsonb_agg(jsonb_build_object('id',r.id,'title',r.title,'mode',r.mode,
         'starts_at',r.starts_at,'state',r.state,'notes',r.notes) ORDER BY r.starts_at,r.id)
       FROM public.interview_rounds r WHERE r.owner_id=:owner AND r.application_id=a.id) AS rounds
      FROM public.job_applications a
      LEFT JOIN public.resume_versions v ON (v.owner_id,v.id)=(a.owner_id,a.version_id)
      JOIN public.job_descriptions j ON (j.owner_id,j.id)=(a.owner_id,a.job_id)
      WHERE a.owner_id=:owner"""
    if id is not None:
        sql += " AND a.id=:id"
    rows = (await store.query(sql + " ORDER BY a.id", id=id)).all()
    result = []
    for row in rows:
        status = row.history[0]["status"]
        result.append(
            Application(
                rounds=row.rounds or [],
                resume_version=ApprovedChoice(
                    id=row.version_id,
                    number=row.version_number,
                    match_id=row.match_id,
                    created_at=row.approved_at,
                )
                if row.version_id
                else None,
                recruiter=row.recruiter,
                notes=row.notes,
                applied_on=row.applied_on,
                follow_up_at=row.follow_up_at,
                id=row.id,
                job_id=row.job_id,
                title=row.title,
                company=row.company,
                number=row.number,
                revision=row.revision,
                status=status,
                allowed=NEXT[status],
                history=row.history,
            )
        )
    return sorted(result, key=lambda a: a.history[0].occurred_at, reverse=True)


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


ELIGIBLE = """FROM public.resume_versions v
    JOIN public.match_analyses m ON (m.owner_id,m.id)=(v.owner_id,v.match_id)
    WHERE v.owner_id=:owner AND m.job_id=:job"""


async def choices(store, id):
    current = await read(store, id)
    rows = await store.query(
        "SELECT v.id,v.match_id,v.number,v.created_at "
        + ELIGIBLE
        + " ORDER BY v.created_at DESC,v.id",
        job=current.job_id,
    )
    return [ApprovedChoice.model_validate(row) for row in rows.mappings()]


async def link(store, id, data):
    current = await read(store, id)
    if current.revision != data.revision:
        raise stale()
    if data.version_id is not None:
        eligible = await store.query(
            "SELECT v.id " + ELIGIBLE + " AND v.id=:version",
            job=current.job_id,
            version=data.version_id,
        )
        if not eligible.scalar_one_or_none():
            raise missing()
    try:
        updated = await store.query(
            """UPDATE public.job_applications SET revision=revision+1,
            version_id=:version WHERE owner_id=:owner AND id=:id AND revision=:revision RETURNING id""",
            version=data.version_id,
            id=id,
            revision=data.revision,
        )
    except IntegrityError as exc:
        # The source could disappear between the eligibility check and FK validation.
        if getattr(exc.orig, "sqlstate", None) == "23503":
            raise stale() from exc
        raise
    if updated.scalar_one_or_none() is None:
        raise stale()
    return await read(store, id)


async def edit(store, id, data):
    current = await read(store, id)
    if current.revision != data.revision:
        raise stale()
    changed = (
        await store.query(
            """UPDATE public.job_applications
      SET revision=revision+1,recruiter=:recruiter,notes=:notes,applied_on=:applied_on,follow_up_at=:follow_up_at
      WHERE owner_id=:owner AND id=:id AND revision=:revision RETURNING revision""",
            id=id,
            **data.model_dump(),
        )
    ).scalar_one_or_none()
    if changed is None:
        raise stale()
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
