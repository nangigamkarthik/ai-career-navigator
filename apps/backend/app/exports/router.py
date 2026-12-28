from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, Request, Response
from fastapi.responses import JSONResponse

from app.documents.service import DocumentError
from app.exports.schemas import Archive, ExportRequest, JobRef
from app.exports.service import ExportError
from app.identity.router import BODY_ERRORS, ERRORS, Bearer, IdentityRoute, problem
from app.identity.schemas import Problem

router = APIRouter(prefix="/api/v1", tags=["exports"], route_class=IdentityRoute)
READ_ERRORS = {**ERRORS, 404: {"model": Problem}, 422: BODY_ERRORS[422]}


def failure(exc: ExportError) -> JSONResponse:
    return problem(exc.status, exc.code, "This export is unavailable.")


@router.post(
    "/me/export",
    status_code=202,
    response_model=JobRef,
    responses={**ERRORS, **BODY_ERRORS, 409: {"model": Problem}},
)
async def request_export(
    request: Request,
    response: Response,
    token: Bearer,
    data: ExportRequest,
    key: Annotated[
        str, Header(alias="Idempotency-Key", min_length=16, max_length=128, pattern=r"^[ -~]+$")
    ],
):
    try:
        job = await request.app.state.exports.submit(token, key, data)
    except ExportError as exc:
        return failure(exc)
    response.headers["Location"] = f"/api/v1/background-jobs/{job.id}"
    return job


@router.get("/background-jobs/{id}", response_model=JobRef, responses=READ_ERRORS)
async def job_status(request: Request, token: Bearer, id: UUID):
    try:
        return await request.app.state.exports.status(token, id)
    except ExportError as exc:
        if exc.status == 404:
            try:
                return await request.app.state.documents.status(token, id)
            except DocumentError as error:
                if error.status != 404:
                    raise
                return await request.app.state.tailoring.status(token, id)
        return failure(exc)


@router.get(
    "/downloads/{id}",
    response_model=Archive,
    responses={**READ_ERRORS, 409: {"model": Problem}, 410: {"model": Problem}},
)
async def download_export(request: Request, response: Response, token: Bearer, id: UUID):
    try:
        archive = await request.app.state.exports.download(token, id)
    except ExportError as exc:
        return failure(exc)
    response.headers["Content-Disposition"] = 'attachment; filename="career-navigator-account.json"'
    response.headers["X-Content-Type-Options"] = "nosniff"
    return archive
