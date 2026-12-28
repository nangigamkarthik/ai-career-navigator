import asyncio
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from uuid import uuid4

from app.identity.sessions import InvalidSession, digest
from app.matching.extract import Catalog, suggest
from app.matching.schemas import Job, Match, MatchError, Workspace, missing, stale
from app.matching.score import POLICY, compare, evidence
from app.matching.store import Store


def require(row):
    if row is None:
        raise missing()
    return row


async def read_match(store, id):
    row = dict(require(await store.match(id)))
    row.update(row.pop("breakdown"))
    return Match(**row)


async def latest(store, id):
    row = require(await store.job(id))
    series = row["series_id"]
    await store.lock(series)
    if await store.latest(series) != row["number"]:
        raise stale()
    return row


class MatchingService:
    def __init__(self, sessions):
        self.sessions = sessions

    @asynccontextmanager
    async def scoped(self, token):
        sid, owner = self.sessions.principal(token)
        async with self.sessions.sessions.begin() as db:
            store = Store(db, owner)
            if not await store.scope(sid):
                raise InvalidSession
            yield store

    async def workspace(self, token):
        async with self.scoped(token) as store:
            snapshot = await store.latest_snapshot()
            return Workspace(
                jobs=await store.jobs(),
                matches=await store.recent(),
                snapshot_id=snapshot.id if snapshot else None,
                snapshot_number=snapshot.number if snapshot else None,
                facts=evidence(snapshot.facts, Catalog(await store.catalog())) if snapshot else [],
            )

    async def create(self, token, data):
        async with self.scoped(token) as store:
            await store.lock("jobs")
            if len(await store.jobs()) >= 50:
                raise MatchError(409, "job_limit")
            cat = Catalog(await store.catalog())
            title, company, items, warnings = await asyncio.to_thread(suggest, data.text, cat)
            id = await store.insert_job(
                uuid4(), 1, title, company, data.text, items, False, warnings
            )
            return Job(**await store.job(id))

    async def read(self, token, id):
        async with self.scoped(token) as store:
            return Job(**require(await store.job(id)))

    async def revise(self, token, id, data):
        async with self.scoped(token) as store:
            base = await latest(store, id)
            cat = Catalog(await store.catalog())
            await asyncio.to_thread(cat.validate, base["text"], data.requirements)
            id = await store.insert_job(
                base["series_id"],
                base["number"] + 1,
                data.title,
                data.company,
                base["text"],
                data.requirements,
                data.confirm,
                base["warnings"],
            )
            return Job(**await store.job(id))

    async def delete(self, token, id, number):
        async with self.scoped(token) as store:
            row = await latest(store, id)
            if row["number"] != number:
                raise stale()
            await store.delete_series(row["series_id"])

    async def result(self, token, id):
        async with self.scoped(token) as store:
            return await read_match(store, id)

    async def evaluate(self, token, data):
        async with self.scoped(token) as store:
            data = data.model_copy(update={"fact_ids": sorted(data.fact_ids)})
            day = datetime.now(UTC).date()
            params = dict(digest=digest(data.model_dump_json()), policy=POLICY, day=day)
            existing = await store.reuse(params)
            if existing:
                return await read_match(store, existing), False
            job = Job(**await latest(store, data.job_id))
            if not job.confirmed:
                raise MatchError(409, "confirm_job")
            snapshot = require(await store.latest_snapshot())
            if snapshot.id != data.snapshot_id:
                if not await store.owns_snapshot(data.snapshot_id):
                    raise missing()
                raise stale()
            cat = Catalog(await store.catalog())
            facts = snapshot.facts
            selected = set(data.fact_ids)
            if not selected.issubset({f.id for f in evidence(facts, cat)}):
                raise missing()
            resume = None
            if data.document_id:
                doc = require(await store.document(data.document_id))
                if doc.revision != data.document_revision:
                    raise stale()
                if not doc.result or not doc.result["sections"]:
                    raise MatchError(409, "empty_resume")
                sections = doc.result["sections"]
                corrections = doc.corrections or [None] * len(sections)
                resume = "\n".join(
                    c or s["text"] for c, s in zip(corrections, sections, strict=True)
                )
            breakdown = await asyncio.to_thread(compare, job, facts, selected, cat, day, resume)
            id = await store.save_match(data, breakdown, params)
            return await read_match(store, id or await store.reuse(params)), id is not None
