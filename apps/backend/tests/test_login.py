import asyncio
import json
import secrets
from pathlib import Path
from time import monotonic
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from app.identity.credentials import IdentityBusy, InvalidCredentials
from app.identity.schemas import Login
from app.identity.service import IdentityService

cases = json.loads(
    (Path(__file__).resolve().parents[3] / "packages/api-contracts/login.json").read_text()
)


def test_real_password_verification_and_account_lookup():
    sessions = MagicMock()
    service = IdentityService(sessions)
    password = " " + secrets.token_urlsafe(24) + " "
    data = Login(email=cases["request"]["email"], password=password)
    member = MagicMock(user_id=uuid4(), encoded=service.hasher.hash(password))
    session = sessions.return_value.__aenter__.return_value
    result = MagicMock()
    session.execute = AsyncMock(return_value=result)
    result.one_or_none.return_value = member

    assert asyncio.run(service.authenticate(data)) == member.user_id
    query, params = session.execute.call_args.args
    assert params == {"email": "learner@example.com"}
    assert "login_credential(:email)" in str(query)
    assert password not in repr(data)

    with pytest.raises(InvalidCredentials):
        asyncio.run(service.authenticate(Login(email=data.email, password=password.strip())))
    result.one_or_none.return_value = None
    with pytest.raises(InvalidCredentials):
        asyncio.run(service.authenticate(data))
    result.one_or_none.return_value = MagicMock(encoded="invalid")
    with pytest.raises(InvalidCredentials):
        asyncio.run(service.authenticate(data))


def test_exhausted_budget_rejects_before_any_lookup():
    sessions = MagicMock()
    service = IdentityService(sessions)
    data = Login(email=cases["request"]["email"], password=secrets.token_urlsafe(24))
    for _ in range(12):
        service.budget.reserve(monotonic())
    with pytest.raises(IdentityBusy):
        asyncio.run(service.authenticate(data))
    sessions.assert_not_called()
