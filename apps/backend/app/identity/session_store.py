from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.identity.schemas import PreferencesPatch


async def request_erasure(db: AsyncSession, sid: UUID, owner: UUID, revision: int) -> bool | None:
    return await db.scalar(
        text("SELECT public.request_erasure(:sid,:owner,:revision)"),
        {"sid": sid, "owner": owner, "revision": revision},
    )


async def start(db: AsyncSession, sid: UUID, owner: UUID, nonce: bytes, digest: bytes):
    return await db.scalar(
        text("SELECT public.start_family(:sid, :owner, :nonce, :digest)"),
        {"sid": sid, "owner": owner, "nonce": nonce, "digest": digest},
    )


async def lock(db: AsyncSession, digest: bytes):
    rows = await db.execute(text("SELECT * FROM public.lock_refresh(:digest)"), {"digest": digest})
    return rows.one_or_none()


async def rotate(db: AsyncSession, sid: UUID, old: bytes, new: bytes):
    return await db.scalar(
        text("SELECT public.rotate_refresh(:sid, :old, :new)"),
        {"sid": sid, "old": old, "new": new},
    )


async def revoke(db: AsyncSession, sid: UUID, digest: bytes):
    await db.execute(
        text("SELECT public.revoke_family(:sid, :digest)"), {"sid": sid, "digest": digest}
    )


async def preferences(db: AsyncSession, sid: UUID, owner: UUID):
    rows = await db.execute(
        text("SELECT * FROM public.member_settings(:sid, :owner)"), {"sid": sid, "owner": owner}
    )
    return rows.one_or_none()


async def save_preferences(
    db: AsyncSession, sid: UUID, owner: UUID, patch: PreferencesPatch
) -> bool | None:
    return await db.scalar(
        text("SELECT public.save_settings(:sid, :owner, :revision, :theme, :locale)"),
        {
            "sid": sid,
            "owner": owner,
            "revision": patch.revision,
            "theme": patch.theme,
            "locale": patch.locale,
        },
    )
