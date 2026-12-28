import asyncio
import json
import secrets
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID

import pytest
from argon2 import PasswordHasher
from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import SQLAlchemyError

from app.identity.credentials import IdentityBusy
from app.identity.schemas import Account, Registration
from app.identity.service import DuplicateAccount, IdentityService
from app.main import create_app

fixture = json.loads(
    (Path(__file__).resolve().parents[3] / "packages/api-contracts/registration.json").read_text()
)
origin = "http://127.0.0.1:3210"


def send(payload, service=None, source=origin, media="application/json"):
    app = create_app()
    app.state.registration_origins = {origin}
    app.state.identity = service or AsyncMock()

    async def request():
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            return await client.post(
                "/api/v1/auth/register",
                headers={"Origin": source, "Content-Type": media},
                content=payload if isinstance(payload, bytes) else json.dumps(payload),
            )

    response = asyncio.run(request())
    assert response.headers["cache-control"] == "no-store"
    return response


@pytest.mark.parametrize("size", [15, 128])
def test_success(size):
    service = AsyncMock()
    service.register.return_value = Account(**fixture["created"])
    password = " " + "🌿" * (size - 2) + " "
    response = send({"email": fixture["inputEmail"], "password": password}, service)
    assert response.status_code == 201
    assert response.json() == fixture["created"]
    data = service.register.call_args.args[0]
    assert data.email == fixture["created"]["email"]
    assert data.password.get_secret_value() == password
    assert password not in repr(data)
    assert "set-cookie" not in response.headers


@pytest.mark.parametrize(
    "changes",
    [
        {"email": "broken"},
        {"email": "Someone <learner@example.com>"},
        {"password": "x" * 14},
        {"password": "x" * 129},
        {"password": 123456},
        {"role": "curator"},
        {"owner_id": "someone_else"},
        {"password": None},
    ],
)
def test_reject_invalid_fields(changes):
    secret = secrets.token_urlsafe(18)
    payload = {"email": fixture["inputEmail"], "password": secret, **changes}
    service = AsyncMock()
    response = send(payload, service)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == fixture["invalid"]["code"]
    assert secret not in response.text and payload["email"] not in response.text
    service.register.assert_not_called()


@pytest.mark.parametrize(
    ("body", "source", "media", "status"),
    [
        (b"{", origin, "application/json", 400),
        (b"{}", "https://unknown.example", "application/json", 403),
        (b"{}", "null", "application/json", 403),
        (b"{}", "http://localhost:3211", "application/json", 403),
        (b"{} ", origin, "text/plain", 415),
        (b"x" * 4097, origin, "application/json", 413),
    ],
)
def test_transport(body, source, media, status):
    assert send(body, source=source, media=media).status_code == status


@pytest.mark.parametrize(
    ("error", "status"),
    [(DuplicateAccount, 409), (IdentityBusy, 429), (SQLAlchemyError, 503), (RuntimeError, 500)],
)
def test_safe_errors(error, status, caplog):
    secret = secrets.token_urlsafe(24)
    service = AsyncMock()
    service.register.side_effect = error(secret)
    response = send({"email": fixture["inputEmail"], "password": secret}, service)
    assert response.status_code == status
    assert secret not in response.text + caplog.text
    assert fixture["inputEmail"] not in response.text + caplog.text
    if status == 429:
        assert response.headers["retry-after"] == "60"


def test_real_hash_and_salt():
    sessions = MagicMock()
    session = sessions.begin.return_value.__aenter__.return_value
    session.execute = AsyncMock(return_value=MagicMock(rowcount=1))
    service = IdentityService(sessions)
    password = secrets.token_urlsafe(32)
    data = Registration(email=fixture["inputEmail"], password=password)
    hashes = []
    for _ in range(2):
        account = asyncio.run(service.register(data))
        assert isinstance(account.id, UUID)
        values = session.execute.call_args.args[1]
        assert values["id"] == account.id
        assert values["email"] == account.email
        encoded = values["password_hash"]
        assert encoded.startswith("$argon2id$")
        assert PasswordHasher().verify(encoded, password)
        hashes.append(encoded)
    assert hashes[0] != hashes[1]


def test_budget_recovers():
    service = IdentityService(MagicMock())
    for _ in range(12):
        service.budget.reserve(0)
    with pytest.raises(IdentityBusy):
        service.budget.reserve(59)
    service.budget.reserve(60)
