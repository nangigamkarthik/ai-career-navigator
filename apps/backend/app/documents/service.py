import hashlib
import json

from app.documents.schemas import MAX_BYTES, Document, Section, Summary
from app.documents.store import scoped
from app.exports.schemas import JobRef
from app.identity.sessions import digest


class DocumentError(Exception):
    def __init__(self, status, code):
        self.status, self.code = status, code


def classify(name, mime, data):
    if len(data) > MAX_BYTES:
        raise DocumentError(413, "upload_large")
    if not name or len(name) > 255 or any(c in name for c in "/\\:\x00\r\n"):
        raise DocumentError(422, "invalid_document")
    for fmt, signature, media in (
        ("pdf", b"%PDF-", "application/pdf"),
        (
            "docx",
            b"PK\x03\x04",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ),
    ):
        if (
            name.lower().endswith("." + fmt)
            and data.startswith(signature)
            and mime in (None, "", "application/octet-stream", media)
        ):
            return fmt
    raise DocumentError(415, "invalid_document")


def reference(row):
    job = JobRef(id=row.id, status=row.state, expires_at=None, error_code=row.error_code)
    if row.state == "succeeded":
        job.result_url = f"/api/v1/documents/{row.id}"
    elif row.state in ("running", "queued"):
        job.retry_after_seconds = 1
    return job


def require(row, revision=None):
    if not row:
        raise DocumentError(404, "document_missing")
    if revision is not None and row.revision != revision:
        raise DocumentError(409, "stale_document")
    return row


def document(row):
    result = row.result or {"sections": [], "warnings": []}
    sections = result["sections"]
    corrections = row.corrections or [None] * len(sections)
    return Document(
        **Summary.model_validate(row, from_attributes=True).model_dump(),
        sections=[Section(**s, correction=c) for s, c in zip(sections, corrections, strict=True)],
        warnings=result["warnings"],
    )


class DocumentService:
    def __init__(self, sessions):
        self.sessions = sessions

    async def submit(self, token, key, fmt, data):
        hashed, sha = digest(key), hashlib.sha256(data).digest()
        async with scoped(self.sessions, token) as store:
            await store.lock_intake()
            old = await store.duplicate(hashed)
            if old:
                if old.sha256 != sha or old.format != fmt:
                    raise DocumentError(409, "key_conflict")
                return reference(old)
            if len(await store.all()) >= 10:
                raise DocumentError(409, "document_limit")
            return reference(await store.insert(hashed, sha, fmt, data))

    async def list(self, token):
        async with scoped(self.sessions, token) as store:
            return await store.all()

    async def status(self, token, id):
        async with scoped(self.sessions, token) as store:
            return reference(require(await store.get(id, status=True)))

    async def read(self, token, id):
        async with scoped(self.sessions, token) as store:
            return document(require(await store.get(id)))

    async def correct(self, token, id, request):
        async with scoped(self.sessions, token) as store:
            row = require(await store.get(id, write=True), request.revision)
            if not row.result or len(request.corrections) != len(row.result["sections"]):
                raise DocumentError(422, "invalid_corrections")
            await store.update(id, json.dumps(request.corrections))
            return document(await store.get(id))

    async def delete(self, token, id, revision):
        async with scoped(self.sessions, token) as store:
            require(await store.get(id, write=True, status=True), revision)
            await store.delete(id)
