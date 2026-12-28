import json
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from sqlalchemy.exc import SQLAlchemyError

from app.identity.schemas import Account, ErrorDetail, FieldError, Problem, Registration
from app.identity.service import DuplicateAccount, RegistrationBusy, RegistrationService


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


class RegistrationRoute(APIRoute):
    """Reject invalid transport and sanitize validation errors before they leave the API."""

    def get_route_handler(self):
        handle = super().get_route_handler()

        async def guarded(request: Request) -> Response:
            if request.headers.get("origin") not in request.app.state.registration_origins:
                return problem(403, "origin_denied", "Untrusted request origin.")
            if (
                request.headers.get("content-type", "").split(";")[0].strip().lower()
                != "application/json"
            ):
                return problem(415, "unsupported_media_type", "Use JSON.")
            length = request.headers.get("content-length", "")
            if not length.isdecimal() or len(length) > 4 or int(length) > 4096:
                return problem(413, "payload_too_large", "Use a JSON body up to 4096 bytes.")
            try:
                json.loads(await request.body())
            except (ValueError, RecursionError):
                return problem(400, "invalid_json", "Use valid JSON.")
            try:
                return await handle(request)
            except RequestValidationError as exc:
                # Never return FastAPI's raw input, arbitrary keys or exception context.
                names = {str(e["loc"][-1]) for e in exc.errors() if e.get("loc")}
                fields = [
                    FieldError(path=key, code="invalid")
                    for key in ("email", "password")
                    if key in names
                ]
                return problem(422, "validation_failed", "Check your registration details.", fields)
            except DuplicateAccount:
                return problem(409, "registration_conflict", "This email is unavailable.")
            except RegistrationBusy:
                return problem(429, "rate_limited", "Please try again in a minute.")
            except (SQLAlchemyError, OSError, TimeoutError):
                return problem(
                    503, "registration_unavailable", "Registration is temporarily unavailable."
                )
            except Exception:
                # Do not propagate driver tracebacks or request data into server logs.
                return problem(500, "internal_error", "Registration failed.")

        return guarded


router = APIRouter(prefix="/api/v1/auth", tags=["identity"], route_class=RegistrationRoute)


def get_registration_service(request: Request) -> RegistrationService:
    return request.app.state.registration


@router.post(
    "/register",
    status_code=201,
    responses={code: {"model": Problem} for code in (400, 403, 409, 413, 415, 422, 429, 500, 503)},
)
async def register(
    data: Registration,
    response: Response,
    service: Annotated[RegistrationService, Depends(get_registration_service)],
) -> Account:
    account = await service.register(data)
    response.headers["Cache-Control"] = "no-store"
    return account
