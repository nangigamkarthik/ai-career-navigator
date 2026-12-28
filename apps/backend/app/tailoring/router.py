from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, Request, Response

from app.exports.schemas import JobRef
from app.identity.router import BODY_ERRORS, ERRORS, Bearer, IdentityRoute
from app.identity.schemas import Problem
from app.tailoring import versions
from app.tailoring.schemas import ChangeSet, Decision, RequestDraft

router = APIRouter(
    prefix="/api/v1",
    tags=["matching", "tailoring"],
    route_class=IdentityRoute,
    responses={**ERRORS, **BODY_ERRORS, 404: {"model": Problem}, 409: {"model": Problem}},
)


@router.post("/tailorings", status_code=202)
async def propose(
    request: Request,
    token: Bearer,
    response: Response,
    data: RequestDraft,
    key: Annotated[
        str, Header(alias="Idempotency-Key", min_length=16, max_length=128, pattern=r"^[ -~]+$")
    ],
) -> JobRef:
    job = await request.app.state.tailoring.submit(token, key, data)
    response.headers["Location"] = f"/api/v1/background-jobs/{job.id}"
    return job


@router.get("/matches/{id}/tailoring")
async def last_draft(request: Request, token: Bearer, id: UUID) -> JobRef:
    return await request.app.state.tailoring.status(token, id, True)


@router.get("/tailorings/{id}")
async def review(request: Request, token: Bearer, id: UUID) -> ChangeSet:
    return await request.app.state.tailoring.review(token, id)


@router.patch("/tailorings/{id}/changes/{change_id}")
async def decide(
    request: Request, token: Bearer, id: UUID, change_id: UUID, data: Decision
) -> ChangeSet:
    return await request.app.state.tailoring.review(token, id, change_id, data)


@router.post("/tailorings/{id}/approve", status_code=201)
async def approve(
    request: Request, token: Bearer, id: UUID, data: versions.Approval
) -> versions.Version:
    return await request.app.state.tailoring.review(token, id, approval=data)


@router.get("/matches/{id}/versions")
async def history(request: Request, token: Bearer, id: UUID) -> list[versions.Version]:
    async with request.app.state.tailoring.scoped(token) as store:
        return await versions.history(store, id)


@router.get("/resume-versions/{id}")
async def version(request: Request, token: Bearer, id: UUID) -> versions.Version:
    async with request.app.state.tailoring.scoped(token) as store:
        return await versions.version(store, id)


@router.post("/resume-versions/{id}/exports", status_code=202)
async def export_pdf(
    request: Request,
    token: Bearer,
    response: Response,
    id: UUID,
    data: versions.PdfRequest,
    key: Annotated[
        str, Header(alias="Idempotency-Key", min_length=16, max_length=128, pattern=r"^[ -~]+$")
    ],
) -> JobRef:
    async with request.app.state.tailoring.scoped(token) as store:
        job = await versions.enqueue(store, id, key)
    response.headers["Location"] = f"/api/v1/background-jobs/{job.id}"
    return job


@router.get(
    "/resume-exports/{id}",
    response_class=Response,
    responses={
        200: {"content": {"application/pdf": {"schema": {"type": "string", "format": "binary"}}}}
    },
)
async def download_pdf(request: Request, token: Bearer, id: UUID):
    async with request.app.state.tailoring.scoped(token) as store:
        content = await versions.pdf_status(store, id, True)
    return Response(
        content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="resume.pdf"',
            "X-Content-Type-Options": "nosniff",
        },
    )
