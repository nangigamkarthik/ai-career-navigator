"""PostgreSQL adapter. Every operation runs in the caller's scoped transaction."""

import json
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.profile.schemas import Fact, Profile, Snapshot


class Store:
    def __init__(self, db: AsyncSession, owner: UUID):
        self.db = db
        self.owner = owner

    async def query(self, sql: str, **params):
        return await self.db.execute(text(sql), {"owner": self.owner, **params})

    async def scope(self, sid: UUID):
        return (await self.query("SELECT public.profile_scope(:sid,:owner)", sid=sid)).scalar_one()

    async def read(self, write=False):
        lock = "FOR UPDATE" if write else "FOR SHARE"
        profile = (
            await self.query(
                f"SELECT id,revision,basics FROM public.profiles WHERE owner_id=:owner {lock}"
            )
        ).one_or_none()
        if profile is None:
            return Profile()
        rows = await self.query("""
            SELECT id,collection,data,revision,created_at,confirmed_at
            FROM public.profile_facts WHERE owner_id=:owner ORDER BY id
        """)
        latest = (
            await self.query(
                "SELECT max(number) FROM public.profile_snapshots WHERE owner_id=:owner"
            )
        ).scalar_one()
        return Profile(
            id=profile.id,
            revision=profile.revision,
            **profile.basics,
            facts=[Fact(**r) for r in rows.mappings()],
            latest_snapshot=latest,
        )

    async def save(self, basics, revision):
        if revision == 0:
            sql = """INSERT INTO public.profiles(owner_id,basics,revision)
                VALUES (:owner,CAST(:basics AS jsonb),1)
                ON CONFLICT(owner_id) DO NOTHING RETURNING id"""
        else:
            sql = """UPDATE public.profiles SET basics=CAST(:basics AS jsonb),revision=revision+1,updated_at=now()
                WHERE owner_id=:owner AND revision=:revision RETURNING id"""
        return (
            await self.query(sql, basics=json.dumps(basics), revision=revision)
        ).scalar_one_or_none()

    async def catalog(self):
        return (
            (
                await self.query(
                    "SELECT id,canonical_name,category,aliases FROM public.skills ORDER BY id"
                )
            )
            .mappings()
            .all()
        )

    async def advance(self, snapshot=False):
        return (
            await self.query(
                """
            UPDATE public.profiles SET revision=revision+1,updated_at=now(),
                snapshot_counter=snapshot_counter+:increment
            WHERE owner_id=:owner RETURNING revision,snapshot_counter
        """,
                increment=int(snapshot),
            )
        ).one()

    async def write_fact(self, collection, data, fact_id=None):
        revision, _ = await self.advance()
        if fact_id is None:
            sql = """INSERT INTO public.profile_facts(owner_id,collection,data,revision)
                VALUES (:owner,:collection,CAST(:data AS jsonb),:revision)"""
        else:
            sql = """UPDATE public.profile_facts SET data=CAST(:data AS jsonb),
                confirmed_at=NULL,revision=:revision WHERE owner_id=:owner AND id=:id
                AND collection=:collection"""
        row = (
            (
                await self.query(
                    sql + " RETURNING id,collection,data,revision,created_at,confirmed_at",
                    data=data.model_dump_json(),
                    id=fact_id,
                    revision=revision,
                    collection=collection,
                )
            )
            .mappings()
            .one()
        )
        return Fact(**row)

    async def remove(self, fact_id):
        await self.query(
            """
            DELETE FROM public.profile_snapshots WHERE owner_id=:owner AND facts @> CAST(:contains AS jsonb)
        """,
            contains=json.dumps([{"id": str(fact_id)}]),
        )
        await self.query(
            "DELETE FROM public.profile_facts WHERE owner_id=:owner AND id=:id", id=fact_id
        )
        await self.advance()

    async def snapshot(self, ids):
        revision, number = await self.advance(snapshot=True)
        rows = await self.query(
            """
            UPDATE public.profile_facts SET confirmed_at=now(),revision=:revision
            WHERE owner_id=:owner AND id=ANY(CAST(:ids AS uuid[]))
            RETURNING id,collection,data,revision,created_at,confirmed_at
        """,
            revision=revision,
            ids=ids,
        )
        saved = {r["id"]: Fact(**r) for r in rows.mappings()}
        facts = [saved[key] for key in ids]
        row = (
            await self.query(
                """
            INSERT INTO public.profile_snapshots(owner_id,number,facts)
            VALUES (:owner,:number,CAST(:facts AS jsonb)) RETURNING id,created_at
        """,
                number=number,
                facts=json.dumps([f.model_dump(mode="json") for f in facts]),
            )
        ).one()
        return Snapshot(id=row.id, number=number, facts=facts, created_at=row.created_at)
