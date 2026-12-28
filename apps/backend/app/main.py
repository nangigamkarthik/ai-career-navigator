import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi import Depends, FastAPI, Request, Response
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.config import Settings, database_url
from app.health import Live, Probe, Readiness
from app.identity.router import router as identity_router
from app.identity.service import RegistrationService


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
    app.state.registration = RegistrationService(sessions)
    app.state.registration_origins = {
        f"http://{host}:{settings.web_port}" for host in ("127.0.0.1", "localhost")
    }
    try:
        yield
    finally:
        await engine.dispose()


def get_readiness(request: Request) -> Readiness:
    return request.app.state.readiness


def create_app() -> FastAPI:
    api = FastAPI(title="Career Navigator", version="1.0.0", lifespan=lifespan)
    api.include_router(identity_router)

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
