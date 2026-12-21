import asyncio
from typing import Literal

from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker


class Live(BaseModel):
    status: Literal["ok"] = "ok"


class Checks(BaseModel, populate_by_name=True):
    database: Literal["ok", "error"]
    schema_version: Literal["ok", "error", "skipped"] = Field(alias="schema")


class Probe(BaseModel):
    status: Literal["ready", "not_ready"]
    checks: Checks


class Readiness:
    def __init__(self, sessions: async_sessionmaker[AsyncSession], head: str, timeout: float):
        self.sessions = sessions
        self.head = head
        self.timeout = timeout

    async def check(self) -> Probe:
        connected = False
        try:
            async with asyncio.timeout(self.timeout), self.sessions() as session:
                await session.execute(text("SELECT 1"))
                connected = True
                revisions = await session.scalars(
                    text("SELECT version_num FROM public.alembic_version")
                )
                if revisions.all() == [self.head]:
                    return Probe(status="ready", checks=Checks(database="ok", schema_version="ok"))
        except (TimeoutError, SQLAlchemyError, OSError):
            # Neither driver messages nor connection details belong in a public probe.
            pass
        return Probe(
            status="not_ready",
            checks=Checks(
                database="ok" if connected else "error",
                schema_version="error" if connected else "skipped",
            ),
        )
