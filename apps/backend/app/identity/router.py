import json
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.exc import SQLAlchemyError

from app.documents.service import DocumentError
from app.identity.credentials import IdentityBusy, InvalidCredentials
from app.identity.schemas import (
    Account,
    Bootstrap,
    DeletionAccepted,
    DeletionRequest,
    ErrorDetail,
    FieldError,
    Grant,
    Login,
    Member,
    PreferencesPatch,
    Problem,
    Registration,
)
from app.identity.service import DuplicateAccount, IdentityService
from app.identity.sessions import InvalidCSRF, InvalidSession, Issued, StaleSettings
from app.matching.schemas import MatchError
from app.profile.service import ProfileError


def problem(
    status: int, code: str, message: str, fields: list[FieldError] | None = None
) -> JSONResponse:
    body = Problem(
        error=ErrorDetail(code=code, message=message, fields=fields or [], request_id=str(uuid4()))
    )
    headers = {"Cache-Control": "no-store"}
    if status == 429:
        headers["Retry-After"] = "60"
    return JSONResponse(body.model_dump(), status_code=status, headers=headers)


class IdentityRoute(APIRoute):
    """Reject invalid transport and sanitize validation errors before they leave the API."""

    def get_route_handler(self):
        handle = super().get_route_handler()

        async def guarded(request: Request) -> Response:
            if (request.method != "GET" or self.path.endswith("/csrf")) and request.headers.get(
                "origin"
            ) not in request.app.state.registration_origins:
                return problem(403, "origin_denied", "Untrusted request origin.")
            profile = "profile" in self.tags
            documents = "documents" in self.tags
            matching = "matching" in self.tags
            if (
                (matching and request.method in ("POST", "PATCH"))
                or (profile and request.method in ("PUT", "PATCH", "POST"))
                or (
                    not profile
                    and not matching
                    and not (documents and request.method == "DELETE")
                    and (
                        self.path.endswith(("/register", "/login", "/export"))
                        or request.method in ("PATCH", "DELETE")
                    )
                )
            ):
                if (
                    request.headers.get("content-type", "").split(";")[0].strip().lower()
                    != "application/json"
                ):
                    return problem(415, "unsupported_media_type", "Use JSON.")
                length = request.headers.get("content-length", "")
                maximum = 400000 if documents or matching else 65536 if profile else 4096
                if not length.isdecimal() or len(length) > 6 or int(length) > maximum:
                    return problem(
                        413, "payload_too_large", f"Use a JSON body up to {maximum} bytes."
                    )
                try:
                    json.loads(await request.body())
                except (ValueError, RecursionError):
                    return problem(400, "invalid_json", "Use valid JSON.")
            try:
                response = await handle(request)
                response.headers["Cache-Control"] = "no-store"
                return response
            except MatchError as exc:
                return problem(exc.status, exc.code, "Check the posting, evidence and revision.")
            except DocumentError as exc:
                return problem(exc.status, exc.code, "Check the resume, revision or upload limit.")
            except ProfileError as exc:
                return problem(exc.status, exc.code, exc.message)
            except InvalidCredentials:
                return problem(401, "invalid_credentials", "Email or password is incorrect.")
            except InvalidSession:
                return problem(401, "invalid_session", "Please sign in again.")
            except InvalidCSRF:
                return problem(403, "csrf_denied", "Session check failed.")
            except StaleSettings:
                return problem(409, "stale_settings", "Settings changed. Load the latest version.")
            except RequestValidationError as exc:
                if "/interviews" in self.path:
                    return problem(
                        422, "invalid_practice", "Check the job, practice settings or answer."
                    )
                if "/applications" in self.path:
                    return problem(
                        422, "invalid_application", "Check the job, status and revision."
                    )
                if "/roadmaps" in self.path:
                    return problem(
                        422, "invalid_roadmap", "Check the path, review and task progress."
                    )
                if self.path.endswith("/assistant"):
                    return problem(422, "invalid_question", "Check the question.")
                if self.path.endswith("/search"):
                    return problem(422, "invalid_search", "Check the keywords and source.")
                if self.path.endswith("/career-recommendations"):
                    return problem(
                        422, "invalid_paths", "Choose two different career paths and a review."
                    )
                if matching:
                    return problem(
                        422, "invalid_comparison", "Check the posting and comparison inputs."
                    )
                if documents:
                    return problem(422, "invalid_document_request", "Check the resume request.")
                if profile:
                    return problem(422, "invalid_profile", "Check the fields, dates and revision.")
                # Never return FastAPI's raw input, arbitrary keys or exception context.
                names = {str(e["loc"][-1]) for e in exc.errors() if e.get("loc")}
                settings = request.method == "PATCH"
                allowed = ("theme", "locale", "revision") if settings else ("email", "password")
                fields = [FieldError(path=key, code="invalid") for key in allowed if key in names]
                message = (
                    "Check your preferences." if settings else "Check your email and password."
                )
                if "exports" in self.tags:
                    message = "Check the export request."
                if request.method == "DELETE":
                    message = "Check the password, confirmation and account revision."
                return problem(422, "validation_failed", message, fields)
            except DuplicateAccount:
                return problem(409, "registration_conflict", "This email is unavailable.")
            except IdentityBusy:
                return problem(429, "rate_limited", "Please try again in a minute.")
            except (SQLAlchemyError, OSError, TimeoutError):
                if self.path.endswith("/register"):
                    return problem(
                        503, "registration_unavailable", "Registration is temporarily unavailable."
                    )
                return problem(
                    503, "auth_unavailable", "Authentication is temporarily unavailable."
                )
            except Exception:
                # Do not propagate driver tracebacks or request data into server logs.
                return problem(500, "internal_error", "Request failed.")

        return guarded


router = APIRouter(prefix="/api/v1", tags=["identity"], route_class=IdentityRoute)


async def get_identity_service(request: Request) -> IdentityService:
    return request.app.state.identity


BODY_ERRORS = {
    400: {"model": Problem},
    413: {"model": Problem, "description": "Content Too Large"},
    415: {"model": Problem},
    422: {"model": Problem, "description": "Unprocessable Content"},
    429: {"model": Problem},
}


@router.post(
    "/auth/register",
    status_code=201,
    responses={**BODY_ERRORS, **{code: {"model": Problem} for code in (403, 409, 500, 503)}},
)
async def register(
    data: Registration,
    response: Response,
    service: Annotated[IdentityService, Depends(get_identity_service)],
) -> Account:
    account = await service.register(data)
    response.headers["Cache-Control"] = "no-store"
    return account


COOKIE = "navigator_refresh"
COOKIE_PATH = "/api/v1/auth"
ERRORS = {code: {"model": Problem} for code in (401, 403, 500, 503)}


def deliver(request: Request, response: Response, issued: Issued) -> Grant:
    response.set_cookie(
        COOKIE,
        issued.refresh,
        max_age=issued.max_age,
        path=COOKIE_PATH,
        secure=request.app.state.secure_cookie,
        httponly=True,
        samesite="strict",
    )
    return issued.grant


@router.post(
    "/auth/login",
    responses={**ERRORS, **BODY_ERRORS},
)
async def login(
    data: Login,
    request: Request,
    response: Response,
    service: Annotated[IdentityService, Depends(get_identity_service)],
) -> Grant:
    owner = await service.authenticate(data)
    return deliver(request, response, await request.app.state.session_service.create(owner))


@router.get("/auth/csrf", responses=ERRORS)
async def bootstrap(request: Request) -> Bootstrap:
    return await request.app.state.session_service.use_cookie(
        "csrf", request.cookies.get(COOKIE, "")
    )


@router.post("/auth/refresh", responses=ERRORS)
async def refresh(request: Request, response: Response) -> Grant:
    issued = await request.app.state.session_service.use_cookie(
        "refresh", request.cookies.get(COOKIE, ""), request.headers.get("x-csrf-token", "")
    )
    return deliver(request, response, issued)


@router.post("/auth/logout", status_code=204, responses=ERRORS)
async def logout(request: Request) -> Response:
    await request.app.state.session_service.use_cookie(
        "logout", request.cookies.get(COOKIE, ""), request.headers.get("x-csrf-token", "")
    )
    response = Response(status_code=204)
    response.delete_cookie(
        COOKIE,
        path=COOKIE_PATH,
        secure=request.app.state.secure_cookie,
        httponly=True,
        samesite="strict",
    )
    return response


async def require_bearer(
    bearer: Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))],
) -> str:
    if not bearer:
        raise InvalidSession
    return bearer.credentials


Bearer = Annotated[str, Depends(require_bearer)]


@router.get("/me", responses=ERRORS)
async def me(request: Request, token: Bearer) -> Member:
    return await request.app.state.session_service.member(token)


@router.patch("/me", responses={**ERRORS, **BODY_ERRORS, 409: {"model": Problem}})
async def update_me(request: Request, token: Bearer, patch: PreferencesPatch) -> Member:
    return await request.app.state.session_service.member(token, patch)


@router.delete(
    "/me",
    status_code=202,
    response_model=DeletionAccepted,
    responses={**ERRORS, **BODY_ERRORS, 409: {"model": Problem}},
)
async def delete_me(
    request: Request,
    response: Response,
    token: Bearer,
    data: DeletionRequest,
    revision: Annotated[str, Header(alias="If-Match", pattern=r'^"[1-9][0-9]{0,9}"$')],
    identity: Annotated[IdentityService, Depends(get_identity_service)],
):
    expected = int(revision[1:-1])
    if expected > 2147483647 or len(request.headers.getlist("if-match")) != 1:
        return problem(422, "validation_failed", "Check the account revision.")
    await request.app.state.session_service.delete_account(token, data.password, expected, identity)
    response.delete_cookie(
        COOKIE,
        path=COOKIE_PATH,
        secure=request.app.state.secure_cookie,
        httponly=True,
        samesite="strict",
    )
    return DeletionAccepted()
