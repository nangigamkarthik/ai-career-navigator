import json

from app.exports.schemas import JobRef
from app.identity.sessions import digest
from app.matching.extract import Catalog
from app.matching.schemas import MatchError, missing, stale
from app.matching.service import latest, require
from app.tailoring import versions
from app.tailoring.gateway import VERSION
from app.tailoring.propose import prepare, render
from app.tailoring.schemas import ChangeSet


def ref(row):
    done = row.ranking is not None
    return JobRef(
        id=row.id,
        status="succeeded" if done else "running" if row.lease else "queued",
        expires_at=None,
        result_url=f"/api/v1/tailorings/{row.id}" if done else None,
        retry_after_seconds=None if done else 1,
    )


async def sources(store, match_id):
    match = require(await store.match(match_id))
    await latest(store, match["job_id"])
    inputs = match["inputs"]
    snap = require(await store.latest_snapshot())
    if str(snap.id) != inputs["snapshot_id"]:
        raise stale()
    if inputs["document_id"]:
        doc = require(await store.document(inputs["document_id"]))
        if doc.revision != inputs["document_revision"]:
            raise stale()
    ids = inputs["fact_ids"]
    current = (
        await store.query(
            """SELECT id,collection,data FROM public.profile_facts WHERE owner_id=:owner
        AND confirmed_at IS NOT NULL AND id=ANY(CAST(:ids AS uuid[]))""",
            ids=ids,
        )
    ).all()
    # Reconfirming an unchanged entry advances its revision without changing its claim.
    claims = {str(f.id): (f.collection, f.data) for f in current}
    if len(claims) != len(ids) or any(
        f["id"] in ids and claims.get(f["id"]) != (f["collection"], f["data"]) for f in snap.facts
    ):
        raise stale()
    return snap.facts, ids, match["breakdown"]["findings"]


class Tailoring:
    def __init__(self, matching):
        self.scoped = matching.scoped

    async def submit(self, token, key, data):
        async with self.scoped(token) as store:
            await store.lock("drafts")
            hashed = digest(key)
            prior = (
                await store.query(
                    "SELECT * FROM public.change_sets WHERE owner_id=:owner AND key_hash=:key",
                    key=hashed,
                )
            ).one_or_none()
            if prior:
                if prior.match_id != data.match_id or prior.mode != data.mode:
                    raise MatchError(409, "key_conflict")
                return ref(prior)
            facts, ids, findings = await sources(store, data.match_id)
            if (
                await store.query("""SELECT count(*) FROM public.change_sets WHERE owner_id=:owner
                AND (ranking IS NULL OR created_at>now()-interval '1 minute')""")
            ).scalar_one() >= 5:
                raise MatchError(429, "generation_limit")
            items, changes = prepare(facts, ids, Catalog(await store.catalog()), findings)
            row = (
                await store.query(
                    """INSERT INTO public.change_sets(owner_id,match_id,key_hash,mode,prompt_version,items,changes)
                VALUES(:owner,:match,:key,:mode,:version,CAST(:items AS jsonb),CAST(:changes AS jsonb)) RETURNING *""",
                    match=data.match_id,
                    key=hashed,
                    mode=data.mode,
                    version=VERSION,
                    items=json.dumps(items),
                    changes=json.dumps(changes),
                )
            ).one()
            return ref(row)

    async def status(self, token, id, by_match=False):
        async with self.scoped(token) as store:
            column = "match_id" if by_match else "id"
            row = (
                await store.query(
                    f"""SELECT id,ranking,lease FROM public.change_sets WHERE owner_id=:owner AND {column}=:id
                ORDER BY created_at DESC LIMIT 1""",
                    id=id,
                )
            ).one_or_none()
            if row is None and not by_match:
                return await versions.pdf_status(store, id)
            return ref(require(row))

    async def review(self, token, id, change_id=None, data=None, approval=None):
        async with self.scoped(token) as store:
            row = require(
                (
                    await store.query(
                        """SELECT * FROM public.change_sets WHERE owner_id=:owner AND id=:id FOR UPDATE""",
                        id=id,
                    )
                ).one_or_none()
            )
            if row.ranking is None:
                raise MatchError(409, "not_ready")
            approved = (
                await store.query(
                    "SELECT id FROM public.resume_versions WHERE owner_id=:owner AND draft_id=:id",
                    id=id,
                )
            ).scalar_one_or_none()
            if approved and (approval or data):
                raise stale()
            if not approved:
                if approval:
                    await store.read()
                inputs = await sources(store, row.match_id)
                if approval:
                    return await versions.approve(store, row, approval, inputs)
            revision = row.revision
            decisions = row.decisions
            if data:
                if revision != data.revision:
                    raise stale()
                if not any(c["id"] == str(change_id) for c in row.changes):
                    raise missing()
                decisions[str(change_id)] = data.decision
                revision += 1
                await store.query(
                    """UPDATE public.change_sets SET decisions=CAST(:decisions AS jsonb),revision=:revision
                    WHERE owner_id=:owner AND id=:id""",
                    decisions=json.dumps(decisions),
                    revision=revision,
                    id=id,
                )
            return ChangeSet(
                state="approved" if approved else "review",
                id=row.id,
                match_id=row.match_id,
                revision=revision,
                created_at=row.created_at,
                prompt_version=row.prompt_version,
                mode=row.mode,
                used=row.used,
                warning=row.warning,
                changes=render(row.changes, row.items, row.ranking, decisions),
            )
