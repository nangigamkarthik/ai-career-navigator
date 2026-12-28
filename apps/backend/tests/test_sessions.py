import asyncio
import secrets
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.identity import session_store as store
from app.identity.credentials import InvalidCredentials
from app.identity.sessions import InvalidCSRF, InvalidSession, SessionService, digest
from app.main import create_app

ORIGIN = "http://127.0.0.1:3210"


@pytest.fixture
def service():
    return SessionService(MagicMock(), secrets.token_hex(32), secrets.token_hex(32))


def family(**changes):
    data = dict(
        sid=uuid4(),
        member_id=uuid4(),
        nonce=secrets.token_bytes(32),
        used=False,
        expires=datetime.now(UTC) + timedelta(days=1),
    )
    return SimpleNamespace(**{**data, **changes})


def test_http_login_and_logout(service, monkeypatch):
    app = create_app()
    app.state.registration_origins = {ORIGIN}
    app.state.identity = AsyncMock()
    row = family()
    app.state.identity.authenticate.return_value = row.member_id
    app.state.session_service = service
    app.state.secure_cookie = True
    monkeypatch.setattr(store, "start", AsyncMock(return_value=True))
    monkeypatch.setattr(store, "lock", AsyncMock(return_value=row))
    monkeypatch.setattr(store, "revoke", AsyncMock())
    settings = SimpleNamespace(email="member@example.com", theme="system", locale="en", revision=1)
    monkeypatch.setattr(store, "preferences", AsyncMock(return_value=settings))

    async def check():
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="https://test/api/v1/",
            headers={"Origin": ORIGIN},
        ) as client:
            payload = {"email": "member@example.com", "password": secrets.token_urlsafe(24)}
            bad = await client.post("auth/login", json=payload, headers={"origin": "null"})
            assert bad.status_code == 403
            login = await client.post("auth/login", json=payload)
            assert login.status_code == 200
            assert set(login.json()) == {"access_token", "csrf_token", "expires_in"}
            assert login.json()["expires_in"] == 600
            cookie = login.headers["set-cookie"].lower()
            for flag in (
                "httponly",
                "samesite=strict",
                "secure",
                "path=/api/v1/auth",
                "max-age=1209600",
            ):
                assert flag in cookie
            assert "domain=" not in cookie and login.headers["cache-control"] == "no-store"
            raw = login.cookies["navigator_refresh"]
            assert store.start.call_args.args[-1] == digest(raw)
            assert raw not in login.text
            _, row.sid, _, row.nonce, _ = store.start.call_args.args
            assert (await client.get("me")).status_code == 401
            me = await client.get(
                "me", headers={"Authorization": "Bearer " + login.json()["access_token"]}
            )
            assert me.json()["id"] == str(row.member_id)
            assert store.preferences.call_args.args[1:] == (row.sid, row.member_id)
            bootstrap = await client.get("auth/csrf")
            assert bootstrap.json()["csrf_token"] == login.json()["csrf_token"]
            for action in ("refresh", "logout"):
                assert (await client.post("auth/" + action)).status_code == 403
            out = await client.post(
                "auth/logout", headers={"x-csrf-token": login.json()["csrf_token"]}
            )
            assert out.status_code == 204 and not out.content
            assert "Max-Age=0" in out.headers["set-cookie"]
            store.revoke.assert_awaited_once()
            app.state.identity.authenticate.side_effect = InvalidCredentials()
            failure = await client.post("auth/login", json=payload)
            assert failure.status_code == 401 and "set-cookie" not in failure.headers
            assert failure.json()["error"]["code"] == "invalid_credentials"
            assert payload["password"] not in failure.text

    asyncio.run(check())


@pytest.mark.parametrize(
    "change", [{"exp": 1}, {"aud": "wrong"}, {"iss": "wrong"}, {"sid": "invalid"}]
)
def test_invalid_grants_do_not_query_db(service, change):
    import jwt

    raw = service.issue(uuid4(), uuid4(), b"nonce", "unused", 600).grant.access_token
    claims = jwt.decode(
        raw, service.access_key, algorithms=["HS256"], audience="career-navigator-web"
    )
    token = jwt.encode({**claims, **change}, service.access_key, algorithm="HS256")
    with pytest.raises(InvalidSession):
        asyncio.run(service.member(token))
    service.sessions.assert_not_called()
    service.sessions.begin.assert_not_called()


def test_session_must_still_be_active(service, monkeypatch):
    token = service.issue(uuid4(), uuid4(), b"nonce", "unused", 600).grant.access_token
    monkeypatch.setattr(store, "preferences", AsyncMock(return_value=None))
    monkeypatch.setattr(store, "start", AsyncMock(return_value=False))
    with pytest.raises(InvalidSession):
        asyncio.run(service.member(token))
    with pytest.raises(InvalidCredentials):
        asyncio.run(service.create(uuid4()))


def test_rotation_and_replay_commit(service, monkeypatch):
    row = family()
    raw = secrets.token_urlsafe(32)
    csrf = service.csrf(row.sid, row.nonce)
    monkeypatch.setattr(store, "lock", AsyncMock(return_value=row))
    monkeypatch.setattr(store, "rotate", AsyncMock(return_value=True))
    monkeypatch.setattr(store, "revoke", AsyncMock())
    with pytest.raises(InvalidCSRF):
        asyncio.run(service.use_cookie("refresh", raw, "wrong"))
    store.rotate.assert_not_called()
    grant = asyncio.run(service.use_cookie("refresh", raw, csrf))
    assert 0 < grant.max_age <= 86400
    assert grant.refresh != raw and grant.grant.csrf_token == csrf
    assert store.rotate.call_args.args[1:] == (row.sid, digest(raw), digest(grant.refresh))
    row.used = True
    with pytest.raises(InvalidSession):
        asyncio.run(service.use_cookie("refresh", raw, csrf))
    store.revoke.assert_awaited_once()
    service.sessions.begin.return_value.__aexit__.assert_called_with(None, None, None)


def test_expired_family(service, monkeypatch):
    monkeypatch.setattr(store, "lock", AsyncMock(return_value=family(expires=datetime.now(UTC))))
    with pytest.raises(InvalidSession):
        asyncio.run(service.use_cookie("csrf", secrets.token_urlsafe(32)))


def test_refresh_transport_and_logout(service, monkeypatch):
    from app.identity.schemas import Grant
    from app.identity.sessions import Issued

    app = create_app()
    app.state.registration_origins = {ORIGIN}
    app.state.session_service = service
    app.state.secure_cookie = True
    row = family()
    csrf = service.csrf(row.sid, row.nonce)
    monkeypatch.setattr(store, "lock", AsyncMock(return_value=row))
    monkeypatch.setattr(store, "rotate", AsyncMock(return_value=True))
    monkeypatch.setattr(store, "revoke", AsyncMock())

    # Isolate the actual ASGI cookie transport from JWT generation.
    def issue(sid, owner, nonce, raw, ttl):
        return Issued(Grant(access_token="fixture", csrf_token=csrf, expires_in=600), raw, ttl)

    monkeypatch.setattr(service, "issue", issue)

    async def check():
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="https://test/api/v1/",
            headers={"Origin": ORIGIN},
        ) as client:
            initial = secrets.token_urlsafe(32)
            headers = {"Cookie": "navigator_refresh=" + initial}
            assert (await client.get("auth/csrf", headers=headers)).json()["csrf_token"] == csrf
            assert (await client.post("auth/logout", headers=headers)).status_code == 403
            headers["x-csrf-token"] = csrf
            response = await client.post("auth/refresh", headers=headers)
            assert response.status_code == 200
            fresh = response.cookies["navigator_refresh"]
            assert fresh != initial and fresh not in response.text
            assert store.rotate.call_args.args[-2:] == (digest(initial), digest(fresh))
            flags = response.headers["set-cookie"].lower()
            for flag in ("secure", "httponly", "samesite=strict", "path=/api/v1/auth"):
                assert flag in flags
            assert "domain=" not in flags
            logout = await client.post("auth/logout", headers={"x-csrf-token": csrf})
            assert logout.status_code == 204 and "Max-Age=0" in logout.headers["set-cookie"]
            assert store.revoke.call_args.args[-1] == digest(fresh)

    asyncio.run(check())


def test_replay_commits_before_rejection(service, monkeypatch):
    row = family(used=True)
    raw = secrets.token_urlsafe(32)
    monkeypatch.setattr(store, "lock", AsyncMock(return_value=row))
    monkeypatch.setattr(store, "revoke", AsyncMock())
    with pytest.raises(InvalidSession):
        asyncio.run(service.use_cookie("refresh", raw, service.csrf(row.sid, row.nonce)))
    store.revoke.assert_awaited_once()
    service.sessions.begin.return_value.__aexit__.assert_called_once_with(None, None, None)


def test_wrong_session_csrf_denies_logout_and_refresh(service, monkeypatch):
    row = family()
    raw = secrets.token_urlsafe(32)
    monkeypatch.setattr(store, "lock", AsyncMock(return_value=row))
    monkeypatch.setattr(store, "revoke", AsyncMock())
    monkeypatch.setattr(store, "rotate", AsyncMock())
    token = asyncio.run(service.use_cookie("csrf", raw))
    assert token.csrf_token == service.csrf(row.sid, row.nonce)
    for action in ("refresh", "logout"):
        with pytest.raises(InvalidCSRF):
            asyncio.run(service.use_cookie(action, raw, service.csrf(uuid4(), row.nonce)))
    store.revoke.assert_not_called()
    store.rotate.assert_not_called()


def test_cookie_routes_reject_foreign_origins(service):
    app = create_app()
    app.state.registration_origins = {ORIGIN}
    app.state.session_service = service

    async def request():
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="https://test/api/v1/"
        ) as client:
            for route in ("csrf", "login", "refresh", "logout"):
                response = await client.request(
                    "GET" if route == "csrf" else "POST",
                    "auth/" + route,
                    headers={"Origin": "https://other.example"},
                )
                assert response.status_code == 403
                assert response.headers["cache-control"] == "no-store"
            assert (await client.get("me")).status_code == 401

    asyncio.run(request())
    service.sessions.begin.assert_not_called()
