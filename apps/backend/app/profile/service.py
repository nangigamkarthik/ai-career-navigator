from contextlib import asynccontextmanager
from uuid import UUID

from pydantic import ValidationError

from app.identity.sessions import InvalidSession, SessionService
from app.profile.schemas import MODELS, Confirmation, SaveProfile, SkillClaim
from app.profile.store import Store


class ProfileError(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status = status
        self.code = code
        self.message = message


def invalid():
    return ProfileError(422, "invalid_fact", "Check the fields, dates and project status.")


def stale():
    return ProfileError(409, "stale_profile", "Profile changed. Load the latest version.")


def missing():
    return ProfileError(404, "fact_missing", "Entry not found.")


def page(rows, cursor, limit):
    if cursor is not None:
        rows = [row for row in rows if row.id > cursor]
    return {"items": rows[:limit], "next_cursor": rows[limit - 1].id if len(rows) > limit else None}


def find(profile, collection, fact_id):
    for fact in profile.facts:
        if fact.id == fact_id and fact.collection == collection:
            return fact
    raise missing()


def reviewed(profile, request: Confirmation):
    if request.revision != profile.revision:
        raise stale()
    if len(set(request.fact_ids)) != len(request.fact_ids):
        raise invalid()
    owned = {fact.id: fact for fact in profile.facts}
    for key in request.fact_ids:
        if key not in owned:
            raise missing()
        if getattr(owned[key].data, "status", None) == "proposed":
            raise ProfileError(422, "planning_only", "Proposed projects stay in planning.")
    return request.fact_ids


def merge(collection, original, changes):
    if not changes:
        raise invalid()
    try:
        return MODELS[collection].model_validate({**original.model_dump(mode="json"), **changes})
    except ValidationError:
        raise invalid() from None


class ProfileService:
    def __init__(self, auth: SessionService):
        self.auth = auth

    @asynccontextmanager
    async def scoped(self, token):
        sid, owner = self.auth.principal(token)
        async with self.auth.sessions.begin() as db:
            store = Store(db, owner)
            if not await store.scope(sid):
                raise InvalidSession
            yield store

    async def read(self, token):
        async with self.scoped(token) as store:
            return await store.read()

    async def save(self, token, request: SaveProfile):
        async with self.scoped(token) as store:
            if not await store.save(request.model_dump(exclude={"revision"}), request.revision):
                raise stale()
            return await store.read()

    async def skills(self, token, q, cursor, limit):
        from app.profile.schemas import Skill

        async with self.scoped(token) as store:
            catalog = [Skill(**row) for row in await store.catalog()]
        term = q.strip().casefold()
        return page(
            [
                s
                for s in catalog
                if term in s.canonical_name.casefold() or any(term in alias for alias in s.aliases)
            ],
            cursor,
            limit,
        )

    async def mutate(self, token, collection, revision, data=None, fact_id: UUID | None = None):
        async with self.scoped(token) as store:
            profile = await store.read(write=True)
            existing = find(profile, collection, fact_id) if fact_id else None
            if not profile.id or profile.revision != revision:
                raise stale()
            if existing and data is None:
                await store.remove(fact_id)
                return None
            if existing:
                data = merge(collection, existing.data, data)
            if not isinstance(data, MODELS[collection]):
                raise invalid()
            if not existing and len(profile.facts) >= 100:
                raise ProfileError(422, "profile_full", "A profile can hold up to 100 entries.")
            if isinstance(data, SkillClaim):
                if not any(row["id"] == data.skill_id for row in await store.catalog()):
                    raise invalid()
                if any(
                    f.id != fact_id and getattr(f.data, "skill_id", None) == data.skill_id
                    for f in profile.facts
                ):
                    raise ProfileError(
                        409, "duplicate_skill", "That skill is already in your profile."
                    )
            return await store.write_fact(collection, data, fact_id)

    async def confirm(self, token, request):
        async with self.scoped(token) as store:
            profile = await store.read(write=True)
            return await store.snapshot(reviewed(profile, request))
