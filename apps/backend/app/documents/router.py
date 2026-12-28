import logging
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, Request, Response
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartParser

from app.documents.schemas import MAX_BYTES, Corrections, Document, Summary
from app.documents.service import DocumentError, classify
from app.exports.schemas import JobRef
from app.identity.router import BODY_ERRORS, ERRORS, Bearer, IdentityRoute
from app.identity.schemas import Problem

router = APIRouter(prefix="/api/v1/documents", tags=["documents"], route_class=IdentityRoute)
READ = {**ERRORS, 404: {"model": Problem}, 422: BODY_ERRORS[422]}
WRITE = {**READ, **BODY_ERRORS, 409: {"model": Problem}}
FRAMING = 16384
# Malformed boundaries can otherwise end up in parser diagnostics.
logging.getLogger("python_multipart.multipart").disabled = True

UPLOAD = {
    "requestBody": {
        "required": True,
        "content": {
            "multipart/form-data": {
                "schema": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["kind", "file"],
                    "properties": {
                        "kind": {"type": "string", "enum": ["resume"]},
                        "file": {
                            "type": "string",
                            "format": "binary",
                            "description": "Text PDF or DOCX up to 5 MiB",
                        },
                    },
                }
            }
        },
    }
}


async def read_upload(request):
    if (
        request.headers.get("content-type", "").split(";")[0].strip().lower()
        != "multipart/form-data"
    ):
        raise DocumentError(415, "invalid_document")
    length = request.headers.get("content-length", "")
    if not length.isdecimal() or len(length) > 7 or int(length) > MAX_BYTES + FRAMING:
        raise DocumentError(413, "upload_large")

    async def bounded():
        total = 0
        async for part in request.stream():
            total += len(part)
            if total > int(length):
                raise DocumentError(413, "upload_large")
            yield part
        if total != int(length):
            raise DocumentError(400, "invalid_upload")

    parser = MultiPartParser(
        request.headers, bounded(), max_files=1, max_fields=1, max_part_size=64
    )
    parser.spool_max_size = MAX_BYTES + FRAMING
    try:
        form = await parser.parse()
        try:
            file = form.get("file")
            if form.get("kind") != "resume" or not isinstance(file, UploadFile):
                raise DocumentError(422, "invalid_upload")
            data = await file.read(MAX_BYTES + 1)
            if int(length) - len(data) > FRAMING:
                raise DocumentError(413, "upload_large")
            return classify(file.filename, file.content_type, data), data
        finally:
            await form.close()
    except DocumentError:
        raise
    except Exception:
        raise DocumentError(400, "invalid_upload") from None


@router.post("", status_code=202, response_model=JobRef, responses=WRITE, openapi_extra=UPLOAD)
async def submit_document(
    request: Request,
    response: Response,
    token: Bearer,
    key: Annotated[
        str, Header(alias="Idempotency-Key", min_length=16, max_length=128, pattern=r"^[ -~]+$")
    ],
):
    request.app.state.session_service.principal(token)
    fmt, data = await read_upload(request)
    job = await request.app.state.documents.submit(token, key, fmt, data)
    response.headers["Location"] = f"/api/v1/background-jobs/{job.id}"
    return job


@router.get("", response_model=list[Summary], responses=READ)
async def list_documents(request: Request, token: Bearer):
    return await request.app.state.documents.list(token)


@router.get("/{id}", response_model=Document, responses=READ)
async def read_document(request: Request, token: Bearer, id: UUID):
    return await request.app.state.documents.read(token, id)


@router.patch("/{id}", response_model=Document, responses=WRITE)
async def correct_document(request: Request, token: Bearer, id: UUID, data: Corrections):
    return await request.app.state.documents.correct(token, id, data)


@router.delete("/{id}", status_code=204, responses=WRITE)
async def remove_document(
    request: Request,
    token: Bearer,
    id: UUID,
    revision: Annotated[str, Header(alias="If-Match", pattern=r'^"[1-9][0-9]{0,9}"$')],
):
    await request.app.state.documents.delete(token, id, int(revision[1:-1]))
