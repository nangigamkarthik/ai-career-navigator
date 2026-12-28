import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi import Depends, FastAPI, Request, Response
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.config import Settings, database_url
from app.documents.router import router as document_router
from app.documents.service import DocumentService
from app.exports.router import router as export_router
from app.exports.service import ExportService
from app.health import Live, Probe, Readiness
from app.identity.router import router as identity_router
from app.identity.service import IdentityService
from app.identity.sessions import SessionService
from app.matching.router import router as matching_router
from app.matching.service import MatchingService
from app.profile.router import router as profile_router
from app.profile.service import ProfileService
from app.tailoring.router import router as tailoring_router
from app.tailoring.service import Tailoring


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = Settings.load()
    logging.getLogger("uvicorn").setLevel(settings.log_level.upper())
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    head = ScriptDirectory.from_config(config).get_current_head()
    if not head:
        raise RuntimeError("No migration head configured")
    engine = create_async_engine(
        database_url("navigator_app", settings.password.get_secret_value()),
        pool_size=4,
        max_overflow=0,
        pool_timeout=0.4,
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": 2, "options": "-c statement_timeout=800"},
    )
    sessions = async_sessionmaker(engine)
    app.state.readiness = Readiness(sessions, head, settings.timeout)
    app.state.registration_origins = {
        f"http://{host}:{settings.web_port}" for host in ("127.0.0.1", "localhost")
    }
    try:
        # Generate one dummy password hash per process, off the event loop.
        app.state.identity = await asyncio.to_thread(IdentityService, sessions)
        app.state.session_service = SessionService(
            sessions, settings.access_key.get_secret_value(), settings.csrf_key.get_secret_value()
        )
        app.state.exports = ExportService(app.state.session_service, app.state.identity)
        app.state.profile = ProfileService(app.state.session_service)
        app.state.documents = DocumentService(app.state.session_service)
        app.state.matching = MatchingService(app.state.session_service)
        app.state.tailoring = Tailoring(app.state.matching)
        app.state.secure_cookie = not settings.loopback_http
        yield
    finally:
        await engine.dispose()


async def get_readiness(request: Request) -> Readiness:
    return request.app.state.readiness


def create_app() -> FastAPI:
    api = FastAPI(title="Career Navigator", version="1.0.0", lifespan=lifespan)
    api.include_router(identity_router)
    api.include_router(export_router)
    api.include_router(profile_router)
    api.include_router(document_router)
    api.include_router(matching_router)
    api.include_router(tailoring_router)

    @api.get("/api/v1/health/live")
    async def live(response: Response) -> Live:
        response.headers["Cache-Control"] = "no-store"
        return Live()

    @api.get("/api/v1/health/ready", responses={503: {"model": Probe}})
    async def ready(
        response: Response, checker: Annotated[Readiness, Depends(get_readiness)]
    ) -> Probe:
        result = await checker.check()
        response.headers["Cache-Control"] = "no-store"
        if result.status != "ready":
            response.status_code = 503
        return result

    return api


app = create_app()
