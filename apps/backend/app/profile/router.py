from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from pydantic import BaseModel, ConfigDict

from app.identity.router import BODY_ERRORS, ERRORS, Bearer, IdentityRoute
from app.identity.schemas import Problem
from app.profile.schemas import (
    CatalogPage,
    Collection,
    Confirmation,
    Fact,
    FactInput,
    FactPage,
    Profile,
    Revision,
    SaveProfile,
    Snapshot,
)
from app.profile.service import ProfileService, invalid, page


async def service(request: Request) -> ProfileService:
    return request.app.state.profile


Service = Annotated[ProfileService, Depends(service)]
Limit = Annotated[int, Query(ge=1, le=100)]
router = APIRouter(
    prefix="/api/v1",
    tags=["profile"],
    route_class=IdentityRoute,
    responses={**ERRORS, **BODY_ERRORS, 404: {"model": Problem}, 409: {"model": Problem}},
)


class FactPatch(BaseModel):
    model_config = ConfigDict(extra="allow", hide_input_in_errors=True)
    revision: Revision


async def precondition(
    request: Request, tag: Annotated[str, Header(alias="If-Match", pattern=r'^"[1-9][0-9]{0,9}"$')]
) -> int:
    if len(request.headers.getlist("if-match")) != 1 or int(tag[1:-1]) > 2147483647:
        raise invalid()
    return int(tag[1:-1])


Expected = Annotated[int, Depends(precondition)]


@router.get("/profile")
async def profile(token: Bearer, svc: Service) -> Profile:
    return await svc.read(token)


@router.put("/profile")
async def save_profile(token: Bearer, svc: Service, data: SaveProfile) -> Profile:
    return await svc.save(token, data)


@router.get("/skills")
async def skills(
    token: Bearer,
    svc: Service,
    q: Annotated[str, Query(max_length=80)] = "",
    limit: Limit = 25,
    cursor: UUID | None = None,
) -> CatalogPage:
    return await svc.skills(token, q, cursor, limit)


@router.post("/profile/confirm", status_code=201)
async def confirm(token: Bearer, svc: Service, data: Confirmation) -> Snapshot:
    return await svc.confirm(token, data)


@router.get("/profile/{collection}")
async def entries(
    token: Bearer,
    svc: Service,
    collection: Collection,
    limit: Limit = 25,
    cursor: UUID | None = None,
) -> FactPage:
    profile = await svc.read(token)
    return page([f for f in profile.facts if f.collection == collection], cursor, limit)


@router.post("/profile/{collection}", status_code=201)
async def add_entry(
    token: Bearer,
    svc: Service,
    collection: Collection,
    data: FactInput,
    revision: Expected,
    response: Response,
) -> Fact:
    fact = await svc.mutate(token, collection, revision, data)
    response.headers["Location"] = f"/api/v1/profile/{collection}/{fact.id}"
    return fact


@router.patch("/profile/{collection}/{id}")
async def edit_entry(
    token: Bearer, svc: Service, collection: Collection, id: UUID, data: FactPatch
) -> Fact:
    return await svc.mutate(token, collection, data.revision, data.model_extra, id)


@router.delete("/profile/{collection}/{id}", status_code=204)
async def remove_entry(
    token: Bearer, svc: Service, collection: Collection, id: UUID, revision: Expected
) -> Response:
    await svc.mutate(token, collection, revision, fact_id=id)
    return Response(status_code=204)
