import asyncio
import json

from sqlalchemy import text

from app.documents.schemas import MAX_REPLY
from app.documents.worker import exchange


async def process_pdf(engine):
    async with engine.begin() as db:
        row = (await db.execute(text("SELECT * FROM public.claim_pdf()"))).one_or_none()
    if row is None:
        return False
    payload = json.dumps({"name": row.name, "sections": row.sections}).encode()
    try:
        content = await asyncio.to_thread(exchange, b"RENDER\0" + payload)
        if (
            len(content) > MAX_REPLY
            or not content.startswith(b"%PDF-")
            or not content.rstrip().endswith(b"%%EOF")
        ):
            content = None
    except OSError:
        content = None
    async with engine.begin() as db:
        await db.execute(
            text("SELECT public.finish_pdf(:id,:owner,:lease,:content)"),
            dict(id=row.id, owner=row.owner_id, lease=row.lease, content=content),
        )
    return True
