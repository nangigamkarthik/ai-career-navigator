from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request, Response

from app import practice, practice_store, roadmaps, rounds, tracker
from app.career import PathComparison, PathOptions, PathSelection, careers
from app.identity.router import BODY_ERRORS, ERRORS, Bearer, IdentityRoute
from app.identity.schemas import Problem
from app.matching.schemas import Comparison, Job, Match, Posting, Review, Workspace
from app.matching.service import MatchingService
from app.retrieval.assistant import Answer, Question, ask
from app.retrieval.rank import SearchRequest, SearchResponse
from app.retrieval.service import search


async def service(request: Request) -> MatchingService:
    return request.app.state.matching


Service = Annotated[MatchingService, Depends(service)]
router = APIRouter(
    prefix="/api/v1",
    tags=["matching"],
    route_class=IdentityRoute,
    responses={**ERRORS, **BODY_ERRORS, 404: {"model": Problem}, 409: {"model": Problem}},
)


@router.get("/interviews")
async def practice_history(token: Bearer, svc: Service) -> list[practice.PracticeSummary]:
    async with svc.scoped(token) as store:
        return await practice_store.listing(store)


@router.post("/interviews", status_code=201)
async def start_practice(
    token: Bearer, svc: Service, data: practice.StartPractice, response: Response
) -> practice.PracticeSession:
    async with svc.scoped(token) as store:
        item = await practice_store.create(store, data)
    response.headers["Location"] = f"/api/v1/interviews/{item.id}"
    return item


@router.get("/interviews/{id}")
async def review_practice(token: Bearer, svc: Service, id: UUID) -> practice.PracticeSession:
    async with svc.scoped(token) as store:
        return await practice_store.read(store, id)


@router.post("/interviews/{id}/answers")
async def answer_question(
    token: Bearer, svc: Service, id: UUID, data: practice.SubmitAnswer
) -> practice.PracticeSession:
    async with svc.scoped(token) as store:
        return await practice_store.answer(store, id, data)


@router.delete("/interviews/{id}", status_code=204)
async def delete_practice(
    token: Bearer,
    svc: Service,
    id: UUID,
    revision: Annotated[str, Header(alias="If-Match", pattern=r'^"[1-9][0-9]{0,9}"$')],
):
    async with svc.scoped(token) as store:
        await practice_store.remove(store, id, int(revision[1:-1]))


@router.get("/applications")
async def applications(token: Bearer, svc: Service) -> list[tracker.Application]:
    async with svc.scoped(token) as store:
        return await tracker.listing(store)


@router.post("/applications", status_code=201, responses={200: {"model": tracker.Application}})
async def track_job(
    token: Bearer, svc: Service, data: tracker.Track, response: Response
) -> tracker.Application:
    async with svc.scoped(token) as store:
        item, created = await tracker.create(store, data)
    if created:
        response.headers["Location"] = f"/api/v1/applications/{item.id}"
    else:
        response.status_code = 200
    return item


@router.get("/applications/{id}")
async def application(token: Bearer, svc: Service, id: UUID) -> tracker.Application:
    async with svc.scoped(token) as store:
        return await tracker.read(store, id)


@router.get("/applications/{id}/versions")
async def approved_choices(token: Bearer, svc: Service, id: UUID) -> list[tracker.ApprovedChoice]:
    async with svc.scoped(token) as store:
        return await tracker.choices(store, id)


@router.patch("/applications/{id}")
async def change_status(
    token: Bearer,
    svc: Service,
    id: UUID,
    data: tracker.Transition
    | tracker.Details
    | tracker.ResumeLink
    | rounds.SaveRound
    | rounds.RemoveRound,
) -> tracker.Application:
    async with svc.scoped(token) as store:
        if isinstance(data, (rounds.SaveRound, rounds.RemoveRound)):
            await rounds.write(store, id, data)
            return await tracker.read(store, id)
        if isinstance(data, tracker.ResumeLink):
            return await tracker.link(store, id, data)
        if isinstance(data, tracker.Details):
            return await tracker.edit(store, id, data)
        return await tracker.advance(store, id, data)


@router.delete("/applications/{id}", status_code=204)
async def untrack(
    token: Bearer,
    svc: Service,
    id: UUID,
    revision: Annotated[str, Header(alias="If-Match", pattern=r'^"[1-9][0-9]{0,9}"$')],
):
    async with svc.scoped(token) as store:
        await tracker.remove(store, id, int(revision[1:-1]))


@router.get("/jobs")
async def workspace(token: Bearer, svc: Service) -> Workspace:
    return await svc.workspace(token)


@router.post("/jobs", status_code=201)
async def create_job(token: Bearer, data: Posting, response: Response, svc: Service) -> Job:
    job = await svc.create(token, data)
    response.headers["Location"] = f"/api/v1/jobs/{job.id}"
    return job


@router.get("/jobs/{id}")
async def read_job(token: Bearer, id: UUID, svc: Service) -> Job:
    return await svc.read(token, id)


@router.post("/jobs/{id}/revisions", status_code=201)
async def revise_job(
    token: Bearer, id: UUID, data: Review, response: Response, svc: Service
) -> Job:
    job = await svc.revise(token, id, data)
    response.headers["Location"] = f"/api/v1/jobs/{job.id}"
    return job


@router.delete("/jobs/{id}", status_code=204)
async def remove_job(
    token: Bearer,
    id: UUID,
    svc: Service,
    number: Annotated[str, Header(alias="If-Match", pattern=r'^"[1-9][0-9]{0,9}"$')],
):
    await svc.delete(token, id, int(number[1:-1]))


@router.post("/matches", status_code=201, responses={200: {"model": Match}})
async def compare_job(token: Bearer, data: Comparison, response: Response, svc: Service) -> Match:
    match, created = await svc.evaluate(token, data)
    if created:
        response.headers["Location"] = f"/api/v1/matches/{match.id}"
    else:
        response.status_code = 200
    return match


@router.get("/matches/{id}")
async def read_match(token: Bearer, id: UUID, svc: Service) -> Match:
    return await svc.result(token, id)


@router.post("/assistant")
async def assistant(token: Bearer, svc: Service, data: Question) -> Answer:
    return await ask(svc, token, data)


@router.post("/search")
async def search_evidence(token: Bearer, svc: Service, data: SearchRequest) -> SearchResponse:
    return await search(svc, token, data)


@router.get("/career-recommendations")
async def career_options(token: Bearer, svc: Service) -> PathOptions:
    return await careers(svc, token)


@router.post("/career-recommendations")
async def compare_careers(token: Bearer, svc: Service, data: PathSelection) -> PathComparison:
    return await careers(svc, token, data)


@router.get("/roadmaps")
async def plans(token: Bearer, svc: Service) -> list[roadmaps.PlanSummary]:
    async with svc.scoped(token) as store:
        return await roadmaps.library(store)


@router.post("/roadmaps", status_code=201, responses={200: {"model": roadmaps.Roadmap}})
async def save_plan(
    token: Bearer, svc: Service, data: roadmaps.CreatePlan, response: Response
) -> roadmaps.Roadmap:
    async with svc.scoped(token) as store:
        result, created = await roadmaps.create(store, data)
    if not created:
        response.status_code = 200
    else:
        response.headers["Location"] = f"/api/v1/roadmaps/{result.id}"
    return result


@router.get("/roadmaps/{id}")
async def get_plan(token: Bearer, svc: Service, id: UUID) -> roadmaps.Roadmap:
    async with svc.scoped(token) as store:
        return await roadmaps.read(store, id)


@router.patch("/roadmaps/{id}/tasks/{task_id}")
async def update_task(
    token: Bearer, svc: Service, id: UUID, task_id: UUID, data: roadmaps.Progress
) -> roadmaps.Roadmap:
    async with svc.scoped(token) as store:
        return await roadmaps.update(store, id, task_id, data)
