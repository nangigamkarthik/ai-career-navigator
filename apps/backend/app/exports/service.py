from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.exports.schemas import Archive, ExportRequest, JobRef
from app.identity.service import IdentityService
from app.identity.sessions import InvalidSession, SessionService, digest


class ExportError(Exception):
    def __init__(self, status: int, code: str):
        self.status, self.code = status, code


async def read_job(db: AsyncSession, sid: UUID, owner: UUID, job: UUID, *, download: bool = False):
    row = (
        await db.execute(
            text("SELECT * FROM public.read_export(:sid,:owner,:id,:download)"),
            {"sid": sid, "owner": owner, "id": job, "download": download},
        )
    ).one()
    if not row.authorized:
        raise InvalidSession
    if not row.job_id:
        raise ExportError(404, "export_missing")
    return row


def reference(row) -> JobRef:
    job = JobRef(id=row.job_id, status=row.state, expires_at=row.expiry)
    if job.status in ("queued", "running"):
        job.retry_after_seconds = 1
    elif job.status == "succeeded":
        job.result_url = f"/api/v1/downloads/{job.id}"
    else:
        job.error_code = f"export_{job.status}"
    return job


class ExportService:
    def __init__(self, sessions: SessionService, identity: IdentityService):
        self.sessions = sessions
        self.identity = identity

    async def submit(self, token: str, key: str, data: ExportRequest) -> JobRef:
        sid, owner = await self.sessions.reauthenticate(token, data.password, self.identity)
        async with self.sessions.sessions.begin() as db:
            job = await db.scalar(
                text("SELECT public.request_export(:sid,:owner,:key)"),
                {"sid": sid, "owner": owner, "key": digest(key)},
            )
            if job is None:
                raise InvalidSession
            try:
                return reference(await read_job(db, sid, owner, job))
            except ExportError:
                raise ExportError(409, "key_conflict") from None

    async def status(self, token: str, job: UUID) -> JobRef:
        sid, owner = self.sessions.principal(token)
        async with self.sessions.sessions() as db:
            return reference(await read_job(db, sid, owner, job))

    async def download(self, token: str, job: UUID) -> Archive:
        sid, owner = self.sessions.principal(token)
        async with self.sessions.sessions() as db:
            row = await read_job(db, sid, owner, job, download=True)
            if row.state == "expired":
                raise ExportError(410, "export_expired")
            if row.state != "succeeded":
                raise ExportError(409, "export_unavailable")
            archive = Archive.model_validate_json(row.payload)
            if archive.account.id != owner:
                raise ExportError(404, "export_missing")
            return archive
