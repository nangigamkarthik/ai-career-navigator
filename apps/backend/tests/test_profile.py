import asyncio
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError

from app.main import create_app
from app.profile.schemas import (
    Achievement,
    Certification,
    Confirmation,
    Education,
    Experience,
    Fact,
    Project,
    SaveProfile,
    SkillClaim,
)
from app.profile.service import ProfileError, merge, reviewed


@pytest.mark.parametrize("level", [0, 6, True, "3", 1.5])
def test_skill_levels_are_strict(level):
    with pytest.raises(ValidationError):
        SkillClaim(skill_id=uuid4(), level=level)


@pytest.mark.parametrize(
    "invalid",
    [
        {"status": "done"},
        {"name": "   "},
        {"url": "javascript:alert(1)"},
        {"url": "https://test:pass@example.com"},
        {"description": "a" * 4001},
        {"confirmed_at": "2024-01-01"},
        {"owner_id": str(uuid4())},
    ],
)
def test_project_fields(invalid):
    with pytest.raises(ValidationError):
        Project.model_validate(
            {"name": "Example", "description": "Draft", "status": "proposed", **invalid}
        )


def test_preferences_are_trimmed_and_distinct():
    basics = dict(
        display_name="  Alex  ",
        summary="",
        roles=[" Developer "],
        interests=[],
        locations=[],
        revision=0,
    )
    profile = SaveProfile(**basics)
    assert profile.display_name == "Alex" and profile.roles == ["Developer"]
    with pytest.raises(ValidationError):
        SaveProfile(**{**basics, "roles": ["Developer", " developer "]})


def test_dates_check_the_complete_edit():
    school = Education(institution="Example", qualification="CS", start_date="2024-01-01")
    with pytest.raises(ProfileError):
        merge("education", school, {"end_date": "2023-12-31"})
    assert merge("education", school, {"end_date": "2024-02-29"}).end_date.day == 29
    with pytest.raises(ValidationError):
        Certification(name="Example", issuer="Test", awarded="2024-02-29", expires="2023-05-01")
    with pytest.raises(ValidationError):
        Experience(
            title="Developer",
            employer="Example",
            description="Work",
            kind="job",
            start_date="2023-01-01",
            end_date="9999-01-01",
        )


@pytest.mark.parametrize("date", ["2024-02-31", "9999-10-01", "01/01/2024", "0", 0])
def test_invalid_achievement_dates(date):
    with pytest.raises(ValidationError):
        Achievement(description="Example", occurred_on=date)


def test_review_selection_is_explicit_and_versioned():
    fact = SimpleNamespace(
        id=uuid4(), data=Project(name="Example", description="Draft", status="ongoing")
    )
    planned = SimpleNamespace(
        id=uuid4(), data=Project(name="Idea", description="Draft", status="proposed")
    )
    profile = SimpleNamespace(facts=[fact, planned], revision=4)
    assert reviewed(profile, Confirmation(revision=4, fact_ids=[fact.id])) == [fact.id]
    for ids, rev, status in [
        ([fact.id], 3, 409),
        ([fact.id, planned.id], 4, 422),
        ([fact.id, fact.id], 4, 422),
        ([uuid4()], 4, 404),
    ]:
        with pytest.raises(ProfileError) as error:
            reviewed(profile, Confirmation(revision=rev, fact_ids=ids))
        assert error.value.status == status


def test_profile_transport_and_sanitized_errors():
    app = create_app()
    origin = "http://127.0.0.1:3210"
    app.state.registration_origins = {origin}
    app.state.profile = AsyncMock()
    headers = {"Origin": origin, "Authorization": "Bearer example"}
    body = {"name": "private name", "description": "private description", "status": "completed"}

    async def check():
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="https://test/api/v1/"
        ) as client:
            for path in ("profile", "skills", "profile/projects"):
                assert (await client.get(path)).status_code == 401
            assert (
                await client.get("skills", headers=headers, params={"q": "x" * 81})
            ).status_code == 422
            for change, code in [
                ({}, 422),
                ({"If-Match": "*"}, 422),
                ({"Origin": "null"}, 403),
                ({"Content-Length": "65537"}, 413),
                ({"Content-Type": "text/plain"}, 415),
            ]:
                result = await client.post(
                    "profile/projects", headers={**headers, **change}, json=body
                )
                assert result.status_code == code
                assert "private" not in result.text
                assert result.headers["cache-control"] == "no-store"
            app.state.profile.mutate.assert_not_awaited()
            app.state.profile.mutate.return_value = Fact(
                id=uuid4(),
                collection="projects",
                data=body,
                revision=2,
                created_at=datetime.now(UTC),
                confirmed_at=None,
            )
            result = await client.post(
                "profile/projects", headers={**headers, "If-Match": '"1"'}, json=body
            )
            assert result.status_code == 201 and result.headers["location"].endswith(
                result.json()["id"]
            )

    asyncio.run(check())
