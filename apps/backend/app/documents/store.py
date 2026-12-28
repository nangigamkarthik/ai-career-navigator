"""Queries run with both a verified live session and an explicit owner."""

from contextlib import asynccontextmanager

from sqlalchemy import text

from app.identity.sessions import InvalidSession

FIELDS = "id,format,state,revision,created_at,error_code"


@asynccontextmanager
async def scoped(sessions, token):
    sid, owner = sessions.principal(token)
    async with sessions.sessions.begin() as db:
        if not await db.scalar(
            text("SELECT public.profile_scope(:sid,:owner)"), {"sid": sid, "owner": owner}
        ):
            raise InvalidSession
        yield Store(db, owner)


class Store:
    def __init__(self, db, owner):
        self.db, self.owner = db, owner

    async def query(self, sql, **values):
        return await self.db.execute(text(sql), dict(owner=self.owner, **values))

    async def lock_intake(self):
        # Serialize the quota check and first submission for this owner across sessions.
        await self.query("SELECT pg_advisory_xact_lock(hashtextextended(CAST(:owner AS text),31))")

    async def duplicate(self, key):
        return (
            await self.query(
                f"SELECT {FIELDS},sha256 FROM public.documents WHERE owner_id=:owner AND key_hash=:key",
                key=key,
            )
        ).one_or_none()

    async def all(self):
        return (
            (
                await self.query(
                    f"SELECT {FIELDS} FROM public.documents WHERE owner_id=:owner ORDER BY created_at DESC,id"
                )
            )
            .mappings()
            .all()
        )

    async def insert(self, key, sha, fmt, data):
        return (
            await self.query(
                f"""INSERT INTO public.documents(owner_id,key_hash,sha256,format,content)
           VALUES(:owner,:key,:sha,:fmt,:data) RETURNING {FIELDS}""",
                key=key,
                sha=sha,
                fmt=fmt,
                data=data,
            )
        ).one()

    async def get(self, id, *, write=False, status=False):
        lock = "FOR UPDATE" if write else ""
        extra = "" if status else ", result, corrections"
        return (
            await self.query(
                f"SELECT {FIELDS}{extra} FROM public.documents WHERE owner_id=:owner AND id=:id {lock}",
                id=id,
            )
        ).one_or_none()

    async def update(self, id, values):
        await self.query(
            """UPDATE public.documents SET corrections=CAST(:values AS jsonb),
            revision=revision+1 WHERE owner_id=:owner AND id=:id""",
            id=id,
            values=values,
        )

    async def delete(self, id):
        await self.query("DELETE FROM public.documents WHERE owner_id=:owner AND id=:id", id=id)
