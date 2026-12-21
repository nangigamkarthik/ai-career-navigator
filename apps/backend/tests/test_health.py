import asyncio
import json
import time
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.config import Settings
from app.health import Readiness
from app.main import create_app, get_readiness

contracts = Path(__file__).resolve().parents[3] / "packages/api-contracts"
cases = json.loads((contracts / "probes.json").read_text())


async def request(app, path):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        return await client.get(path)


def test_live_without_database():
    response = asyncio.run(request(create_app(), "/api/v1/health/live"))
    assert response.status_code == 200
    assert response.json() == cases["live"]
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize(
    "scenario, expected",
    [
        ("current", "ready"),
        ("stale", "schemaBehind"),
        ("missing", "schemaBehind"),
        ("offline", "databaseDown"),
        ("timeout", "databaseDown"),
    ],
)
def test_probe(scenario, expected):
    session = MagicMock()
    session.__aenter__.return_value = session
    session.execute = AsyncMock()
    session.scalars = AsyncMock(return_value=MagicMock())
    session.scalars.return_value.all.return_value = ["old" if scenario == "stale" else "head"]
    if scenario == "missing":
        session.scalars.side_effect = SQLAlchemyError("private details")
    if scenario == "offline":
        session.execute.side_effect = SQLAlchemyError("private details")
    if scenario == "timeout":

        async def slow(_):
            await asyncio.sleep(4)

        session.execute.side_effect = slow

    app = create_app()
    app.dependency_overrides[get_readiness] = lambda: Readiness(lambda: session, "head", 0.1)
    started = time.monotonic()
    response = asyncio.run(request(app, "/api/v1/health/ready"))
    assert time.monotonic() - started < 2
    assert response.status_code == (200 if expected == "ready" else 503)
    assert response.headers["cache-control"] == "no-store"
    assert response.json() == cases[expected]
    if expected == "databaseDown":
        session.scalars.assert_not_called()


@pytest.mark.parametrize("value", [None, "short", ""])
def test_invalid_password(value):
    with pytest.raises(ValidationError):
        Settings(password=value)


def test_invalid_budget(monkeypatch):
    monkeypatch.setenv("APP_PASSWORD", "x" * 32)
    monkeypatch.setenv("PROBE_TIMEOUT", "3")
    with pytest.raises(ValidationError) as exc:
        Settings.load()
    assert "x" * 32 not in str(exc.value)


def test_openapi():
    assert json.loads((contracts / "openapi.json").read_text()) == create_app().openapi()
