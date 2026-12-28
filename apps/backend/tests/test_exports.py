import asyncio
import secrets
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.exports import service, worker
from app.exports.schemas import JobRef
from app.main import create_app

ORIGIN = "http://127.0.0.1:3210"


def test_submit_guards_and_location():
    app = create_app()
    app.state.registration_origins = {ORIGIN}
    exports = app.state.exports = AsyncMock()
    job = JobRef(id=uuid4(), status="queued", expires_at=datetime.now(UTC), retry_after_seconds=1)
    exports.submit.return_value = job
    password = secrets.token_hex(20)
    key = secrets.token_hex(16)

    async def check():
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="https://test/api/v1/"
        ) as client:
            data = {"password": password}
            headers = {"origin": ORIGIN, "authorization": "Bearer test", "idempotency-key": key}
            for change, expected in [
                ({"origin": "null"}, 403),
                ({"authorization": ""}, 401),
                ({"idempotency-key": "short"}, 422),
                ({"idempotency-key": "A" * 129}, 422),
                ({"content-type": "text/plain"}, 415),
                ({"content-length": "5000"}, 413),
            ]:
                res = await client.post("me/export", headers={**headers, **change}, json=data)
                assert res.status_code == expected
                assert password not in res.text and key not in res.text
                assert res.headers["cache-control"] == "no-store"
            for extra in ({"owner_id": str(uuid4())}, {"password": "short"}):
                res = await client.post("me/export", headers=headers, json={**data, **extra})
                assert res.status_code == 422
                assert password not in res.text and "owner_id" not in res.text
            exports.submit.assert_not_awaited()
            res = await client.post("me/export", headers=headers, json=data)
            assert res.status_code == 202 and res.headers["location"].endswith(str(job.id))
            assert password not in repr(exports.submit.call_args.args[-1])
            assert (await client.get("downloads/invalid", headers=headers)).status_code == 422

    asyncio.run(check())


@pytest.mark.parametrize(
    ("state", "status"), [("expired", 410), ("running", 409), ("failed", 409), ("cancelled", 409)]
)
def test_download_failure_does_not_return_bytes(monkeypatch, state, status):
    sessions = MagicMock()
    sessions.principal.return_value = (uuid4(), uuid4())
    app = create_app()
    app.state.exports = service.ExportService(sessions, AsyncMock())
    row = SimpleNamespace(state=state, payload=b"private bytes")
    monkeypatch.setattr(service, "read_job", AsyncMock(return_value=row))

    async def check():
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="https://test/api/v1/"
        ) as client:
            res = await client.get(f"downloads/{uuid4()}", headers={"Authorization": "Bearer test"})
            assert res.status_code == status and "private bytes" not in res.text
            assert "content-disposition" not in res.headers
            assert res.headers["cache-control"] == "no-store"

    asyncio.run(check())


@pytest.mark.parametrize(
    "state", ["queued", "running", "succeeded", "failed", "cancelled", "expired"]
)
def test_reference_exposes_only_available_results(state):
    row = SimpleNamespace(state=state, job_id=uuid4(), expiry=datetime.now(UTC))
    ref = service.reference(row)
    assert bool(ref.retry_after_seconds) == (state in ("queued", "running"))
    assert bool(ref.error_code) == (state in ("failed", "cancelled", "expired"))
    assert ref.result_url == (f"/api/v1/downloads/{row.job_id}" if state == "succeeded" else None)


def test_worker_failure_signals_retry_without_logging_input(monkeypatch, caplog):
    engine = MagicMock()
    db = engine.begin.return_value.__aenter__.return_value
    result = MagicMock()
    job = SimpleNamespace(job_id=uuid4(), lease=uuid4())
    result.one_or_none.return_value = job
    db.execute = AsyncMock(return_value=result)
    monkeypatch.setattr(worker, "render", MagicMock(side_effect=ValueError("sensitive input")))
    assert asyncio.run(worker.work_once(engine))
    assert engine.begin.call_count == 2
    assert db.execute.call_args.args[1] == {"job": job.job_id, "lease": job.lease, "archive": None}
    assert "sensitive input" not in caplog.text
