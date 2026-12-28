from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def insert_member(
    session: AsyncSession, user_id: UUID, email: str, password_hash: str
) -> bool:
    # Avoid a check-then-insert race and avoid logging duplicate-key values.
    result = await session.execute(
        text("""INSERT INTO public.users (id, email_key, password_hash)
                VALUES (:id, :email, :password_hash)
                ON CONFLICT DO NOTHING"""),
        {"id": user_id, "email": email, "password_hash": password_hash},
    )
    return result.rowcount == 1
