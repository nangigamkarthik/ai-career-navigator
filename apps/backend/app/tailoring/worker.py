import asyncio
import json

from sqlalchemy import text

from app.tailoring.gateway import rank


async def process_tailoring(engine):
    async with engine.begin() as db:
        row = (await db.execute(text("SELECT * FROM public.claim_tailoring()"))).one_or_none()
    if not row:
        return False
    try:
        order, used, warning = await asyncio.wait_for(
            asyncio.to_thread(rank, row.items, row.mode), 8
        )
    except TimeoutError:
        order, used, warning = list(range(len(row.items))), "rules", "Local ranking timed out."
    async with engine.begin() as db:
        await db.execute(
            text(
                "SELECT public.finish_tailoring(:id,:owner,:lease,CAST(:ranking AS jsonb),:used,:warning)"
            ),
            dict(
                id=row.id,
                owner=row.owner_id,
                lease=row.lease,
                ranking=json.dumps(order),
                used=used,
                warning=warning,
            ),
        )
    return True
