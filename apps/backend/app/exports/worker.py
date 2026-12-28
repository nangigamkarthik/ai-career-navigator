"""Process account erasure and export work. Run with python -m app.exports.worker."""

import asyncio
import logging
import os
from datetime import UTC, datetime
from time import monotonic

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.config import database_url
from app.documents.worker import process_document
from app.exports.schemas import Archive, ExportAccount, SavedPreferences
from app.tailoring.print_worker import process_pdf
from app.tailoring.worker import process_tailoring

logger = logging.getLogger(__name__)


def render(row) -> bytes:
    archive = Archive(
        exported_at=datetime.now(UTC),
        account=ExportAccount(
            id=row.member_id, email=row.email, role=row.member_role, created_at=row.joined
        ),
        settings=SavedPreferences(theme=row.theme, locale=row.locale, revision=row.revision),
    )
    return archive.model_dump_json(indent=2).encode()


async def work_once(engine: AsyncEngine) -> bool:
    async with engine.begin() as db:
        row = (await db.execute(text("SELECT * FROM public.claim_export()"))).one_or_none()
    if row is None:
        return False
    # Never keep the claim transaction open while building an artifact.
    try:
        payload = render(row)
    except Exception:
        logger.warning("Account export rendering failed")
        payload = None
    async with engine.begin() as db:
        await db.execute(
            text("SELECT public.finish_export(:job,:lease,CAST(:archive AS bytea))"),
            {"job": row.job_id, "lease": row.lease, "archive": payload},
        )
    return True


async def erase_once(engine: AsyncEngine) -> bool:
    async with engine.begin() as db:
        result = await db.scalar(text("SELECT public.erase_next()"))
    if result == "retry":
        logger.warning("Account cleanup deferred. Retry scheduled.")
    return result == "erased"


async def run() -> None:
    engine = create_async_engine(
        database_url("navigator_worker", os.environ["WORKER_PASSWORD"]),
        pool_size=1,
        max_overflow=0,
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": 2, "options": "-c statement_timeout=3000"},
    )
    sweep_at = 0.0
    try:
        while True:
            try:
                if monotonic() >= sweep_at:
                    async with engine.begin() as db:
                        await db.execute(text("SELECT public.sweep_exports()"))
                        if await db.scalar(text("SELECT public.sweep_erasure()")):
                            logger.error("Account cleanup overdue by the 24-hour target")
                    sweep_at = monotonic() + 60
                erased = await erase_once(engine)
                exported = await work_once(engine)
                tailored = await process_tailoring(engine)
                printed = await process_pdf(engine)
                if (
                    not await process_document(engine)
                    and not exported
                    and not erased
                    and not tailored
                    and not printed
                ):
                    await asyncio.sleep(1)
            except Exception:
                # Lost DB connections leave only a short lease. No driver messages or row data.
                logger.warning("Account worker unavailable. Retrying.")
                await asyncio.sleep(3)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(run())
