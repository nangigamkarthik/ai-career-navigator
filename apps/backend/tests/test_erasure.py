import asyncio
import secrets
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.identity import session_store
from app.identity.credentials import InvalidCredentials
from app.identity.sessions import InvalidSession, SessionService, StaleSettings
from app.main import create_app


def test_delete_requires_explicit_intent_origin_and_revision():
    app = create_app()
    origin = "http://127.0.0.1:3210"
    app.state.registration_origins = {origin}
    app.state.identity = AsyncMock()
    app.state.session_service = AsyncMock()
    app.state.secure_cookie = True
    remove = app.state.session_service.delete_account
    password = secrets.token_hex(20)
    proof = {"password": password, "confirm": True}
    headers = {"Origin": origin, "Authorization": "Bearer test", "If-Match": '"2"'}

    async def check():
        async with AsyncClient(transport=ASGITransport(app=app), base_url="https://test") as client:

            async def send(body=proof, overrides=None):
                result = await client.request(
                    "DELETE", "/api/v1/me", headers={**headers, **(overrides or {})}, json=body
                )
                assert password not in result.text and result.headers["cache-control"] == "no-store"
                if result.status_code != 202:
                    assert "set-cookie" not in result.headers
                return result

            for value in [False, 1, 0, "true", None]:
                assert (await send({**proof, "confirm": value})).status_code == 422
            for invalid in [
                {"password": password},
                {**proof, "owner_id": str(uuid4())},
                {**proof, "password": "short"},
            ]:
                assert (await send(invalid)).status_code == 422
            for revision in ["", "*", "0", '"0"', 'W/"2"', '"2147483648"', '"1","2"']:
                assert (await send(overrides={"If-Match": revision})).status_code == 422
            for override, code in [
                ({"Origin": "null"}, 403),
                ({"Authorization": ""}, 401),
                ({"Content-Type": "text/plain"}, 415),
                ({"Content-Length": "4100"}, 413),
            ]:
                assert (await send(overrides=override)).status_code == code
            remove.assert_not_awaited()
            for exc, status in [
                (InvalidSession(), 401),
                (InvalidCredentials(), 401),
                (StaleSettings(), 409),
                (TimeoutError(), 503),
            ]:
                remove.side_effect = exc
                assert (await send()).status_code == status
            remove.side_effect = None
            result = await send()
            assert result.status_code == 202 and result.json() == {"status": "deleting"}
            assert remove.call_args.args[2] == 2
            assert (
                "Max-Age=0" in result.headers["set-cookie"]
                and "Secure" in result.headers["set-cookie"]
            )

    asyncio.run(check())


@pytest.mark.parametrize(("outcome", "error"), [(None, InvalidSession), (False, StaleSettings)])
def test_recheck_after_password_verification(monkeypatch, outcome, error):
    service = SessionService(MagicMock(), secrets.token_hex(32), secrets.token_hex(32))
    owner = uuid4()
    sid = uuid4()
    identity = AsyncMock()
    identity.authenticate.return_value = owner
    service.member = AsyncMock(return_value=SimpleNamespace(email="delete@example.com"))
    service.principal = MagicMock(return_value=(sid, owner))
    request = AsyncMock(return_value=outcome)
    monkeypatch.setattr(session_store, "request_erasure", request)
    with pytest.raises(error):
        asyncio.run(service.delete_account("test", secrets.token_hex(20), 3, identity))
    assert request.call_args.args[1:] == (sid, owner, 3)
    identity.authenticate.return_value = uuid4()
    with pytest.raises(InvalidCredentials):
        asyncio.run(service.delete_account("test", secrets.token_hex(20), 3, identity))
    request.assert_awaited_once()
