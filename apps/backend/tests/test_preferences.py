import asyncio
import json
import secrets
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.identity import session_store
from app.identity.sessions import SessionService
from app.main import create_app

fixture = json.loads(
    (Path(__file__).resolve().parents[3] / "packages/api-contracts/preferences.json").read_text()
)
origin = "http://127.0.0.1:3210"


def send(monkeypatch, payload, *, outcome=True, source=origin, auth=True, method="PATCH"):
    app = create_app()
    app.state.registration_origins = {origin}
    service = SessionService(MagicMock(), secrets.token_hex(32), secrets.token_hex(32))
    app.state.session_service = service
    owner = UUID(fixture["initial"]["id"])
    sid = uuid4()
    headers = {"Origin": source}
    if auth:
        token = service.issue(sid, owner, b"nonce", "unused", 600).grant.access_token
        headers["Authorization"] = "Bearer " + token
    expected = fixture["saved" if method == "PATCH" else "initial"]
    row = SimpleNamespace(
        email=expected["email"], revision=expected["revision"], **expected["settings"]
    )
    monkeypatch.setattr(session_store, "preferences", AsyncMock(return_value=row))
    monkeypatch.setattr(session_store, "save_preferences", AsyncMock(return_value=outcome))

    async def request():
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            return await client.request(method, "/api/v1/me", headers=headers, json=payload)

    response = asyncio.run(request())
    assert response.headers["cache-control"] == "no-store"
    if response.status_code == 200:
        assert response.json() == expected
        assert session_store.preferences.call_args.args[1:] == (sid, owner)
    if session_store.save_preferences.called:
        assert session_store.save_preferences.call_args.args[1:3] == (sid, owner)
    return response


def test_get_and_save(monkeypatch):
    assert send(monkeypatch, None, method="GET").status_code == 200
    session_store.save_preferences.assert_not_called()
    assert send(monkeypatch, fixture["update"]).status_code == 200
    assert session_store.save_preferences.call_args.args[-1].locale is None


@pytest.mark.parametrize(
    "payload",
    [
        {"revision": 1},
        {"theme": "dark"},
        {"revision": True, "theme": "dark"},
        {"revision": 0, "locale": "en"},
        {"revision": "1", "theme": "dark"},
        {"revision": 1, "theme": "blue"},
        {"revision": 1, "locale": "unknown"},
        {"revision": 1, "locale": None, "theme": "dark"},
        {"revision": 1, "role": "curator", "theme": "light"},
        {"revision": 1, "owner_id": "foreign-owner", "locale": "en"},
    ],
)
def test_invalid_patch(monkeypatch, payload):
    response = send(monkeypatch, payload)
    assert response.status_code == 422
    assert "foreign-owner" not in response.text
    session_store.save_preferences.assert_not_called()


def test_access_checks(monkeypatch):
    assert send(monkeypatch, fixture["update"], source="null").status_code == 403
    session_store.save_preferences.assert_not_called()
    assert send(monkeypatch, fixture["update"], auth=False).status_code == 401
    session_store.save_preferences.assert_not_called()
    assert send(monkeypatch, fixture["update"], outcome=None).status_code == 401
    session_store.preferences.assert_not_called()


def test_stale_write(monkeypatch):
    response = send(monkeypatch, fixture["update"], outcome=False)
    assert response.status_code == fixture["conflict"]["status"]
    assert response.json()["error"]["code"] == fixture["conflict"]["code"]
    session_store.preferences.assert_not_called()
