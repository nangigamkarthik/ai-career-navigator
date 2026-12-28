import json
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

from app.exports.schemas import JobRef
from app.identity.sessions import digest
from app.matching.extract import Catalog
from app.matching.schemas import MatchError, stale
from app.matching.service import require
from app.profile.schemas import Input, Revision
from app.tailoring.propose import prepare, render


class Approval(Input):
    revision: Revision


class PdfRequest(Input):
    format: Literal["pdf"]
    template: Literal["classic"]


class Section(BaseModel):
    heading: str
    text: str
    fact_ids: list[UUID]


class Version(BaseModel):
    id: UUID
    draft_id: UUID
    match_id: UUID
    number: int
    created_at: datetime
    name: str
    sections: list[Section]


def compose(row, facts, expected):
    items, changes = expected

    def content(entries):
        return [{k: v for k, v in c.items() if k != "id"} for c in entries]

    if row.items != items or content(row.changes) != content(changes):
        raise stale()
    result = []
    by_id = {f["id"]: f["data"] for f in facts}
    for change in render(row.changes, row.items, row.ranking, row.decisions):
        if change.decision not in ("accept", "reject"):
            raise MatchError(409, "pending_review")
        accepted = change.decision == "accept"
        body = change.proposed if accepted else change.original
        if not body:
            continue
        kind = change.path.split("/")[0]
        heading = {"experiences": "Experience", "summary": "Skills"}.get(kind, kind.title())
        if kind == "projects" and not accepted:
            heading += " · " + by_id[str(change.fact_ids[0])]["status"]
        result.append(
            Section(heading=heading, text=body, fact_ids=change.fact_ids).model_dump(mode="json")
        )
    if not result:
        raise MatchError(409, "empty_version")
    return result


async def approve(store, row, data, inputs):
    if row.revision != data.revision:
        raise stale()
    facts, ids, findings = inputs
    sections = compose(row, facts, prepare(facts, ids, Catalog(await store.catalog()), findings))
    # sources() holds the job series lock until commit, including number allocation.
    saved = (
        (
            await store.query(
                """INSERT INTO public.resume_versions(owner_id,draft_id,match_id,number,name,sections)
      SELECT :owner,:draft,:match,coalesce(max(number),0)+1,:name,CAST(:sections AS jsonb)
      FROM public.resume_versions WHERE owner_id=:owner AND match_id=:match RETURNING *""",
                draft=row.id,
                match=row.match_id,
                name=(await store.read()).display_name,
                sections=json.dumps(sections),
            )
        )
        .mappings()
        .one()
    )
    return Version.model_validate(saved)


async def history(store, id):
    require(await store.match(id))
    return [
        Version.model_validate(r)
        for r in (
            await store.query(
                "SELECT * FROM public.resume_versions WHERE owner_id=:owner AND match_id=:id ORDER BY number DESC",
                id=id,
            )
        ).mappings()
    ]


async def version(store, id):
    return Version.model_validate(
        require(
            (
                await store.query(
                    "SELECT * FROM public.resume_versions WHERE owner_id=:owner AND id=:id", id=id
                )
            )
            .mappings()
            .one_or_none()
        )
    )


async def pdf_status(store, id, download=False):
    row = require(
        (
            await store.query(
                """SELECT * FROM public.pdf_jobs WHERE owner_id=:owner AND id=:id AND expires_at>now()""",
                id=id,
            )
        ).one_or_none()
    )
    if download:
        if not row.content:
            raise MatchError(409, "not_ready")
        return row.content
    state = (
        "failed"
        if row.failed
        else "succeeded"
        if row.content
        else "running"
        if row.lease
        else "queued"
    )
    return JobRef(
        id=id,
        status=state,
        expires_at=row.expires_at,
        error_code="export_failed" if row.failed else None,
        result_url=f"/api/v1/resume-exports/{id}" if row.content else None,
        retry_after_seconds=1 if state in ("queued", "running") else None,
    )


async def enqueue(store, id, key):
    await store.lock("pdf")
    await version(store, id)
    hashed = digest(key)
    prior = (
        await store.query(
            "SELECT id,version_id FROM public.pdf_jobs WHERE owner_id=:owner AND key_hash=:key",
            key=hashed,
        )
    ).one_or_none()
    if prior:
        if prior.version_id != id:
            raise MatchError(409, "key_conflict")
        return await pdf_status(store, prior.id)
    if (
        await store.query(
            "SELECT count(*) FROM public.pdf_jobs WHERE owner_id=:owner AND created_at>now()-interval '1 minute'"
        )
    ).scalar_one() >= 5:
        raise MatchError(429, "generation_limit")
    job = (
        await store.query(
            "INSERT INTO public.pdf_jobs(owner_id,version_id,key_hash) VALUES(:owner,:id,:key) RETURNING id",
            id=id,
            key=hashed,
        )
    ).scalar_one()
    return await pdf_status(store, job)
