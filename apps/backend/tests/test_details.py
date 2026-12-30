import pytest
from pydantic import ValidationError

from app.tracker import Details

BASE = dict(revision=1, recruiter=None, notes=None, applied_on=None, follow_up_at=None)


@pytest.mark.parametrize(
    "inputs",
    [
        {"applied_on": "2025-02-29"},
        {"applied_on": "2026-01-01T00:00:00"},
        {"follow_up_at": "2026-01-02T13:15"},
        {"follow_up_at": 1234567890},
        {"recruiter": "x" * 241},
        {"notes": "x" * 4001},
        {"notes": "   "},
        {"owner_id": "other"},
        {"revision": True},
        {"status": "applied"},
    ],
)
def test_reject_invalid_details(inputs):
    with pytest.raises(ValidationError):
        Details.model_validate({**BASE, **inputs})


def test_optional_details_and_boundaries():
    assert Details.model_validate(BASE).notes is None
    data = Details.model_validate(
        {
            **BASE,
            "recruiter": "x" * 240,
            "notes": "x" * 4000,
            "applied_on": "2024-02-29",
            "follow_up_at": "2026-02-01T09:30:00+05:30",
        }
    )
    assert data.applied_on.day == 29
    assert data.follow_up_at.utcoffset().total_seconds() == 19800
    with pytest.raises(ValidationError):
        Details.model_validate({"revision": 1})
