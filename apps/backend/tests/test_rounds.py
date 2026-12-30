from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.rounds import RemoveRound, SaveRound

DATA = dict(
    round_id=None,
    revision=1,
    title="  Technical  ",
    mode="video",
    state="scheduled",
    starts_at="2030-05-01T09:30:00+05:30",
    notes=None,
)


@pytest.mark.parametrize("mode", ["video", "phone", "in_person"])
def test_round(mode):
    data = SaveRound.model_validate({**DATA, "mode": mode})
    assert data.title == "Technical"
    assert data.starts_at.utcoffset().total_seconds() == 19800
    assert data.round_id is None
    assert RemoveRound(revision=1, remove_round_id=uuid4()).revision == 1


@pytest.mark.parametrize(
    "bad",
    [
        {"round_id": "unknown"},
        {"revision": False},
        {"revision": 0},
        {"title": " "},
        {"title": "x" * 121},
        {"mode": "invalid"},
        {"state": "offered"},
        {"starts_at": "2032-01-01T09:30"},
        {"starts_at": 12345678},
        {"starts_at": "2031-02-29T00:00Z"},
        {"notes": "x" * 4001},
        {"owner_id": str(uuid4())},
        {"remove_round_id": str(uuid4())},
    ],
)
def test_invalid_round(bad):
    with pytest.raises(ValidationError):
        SaveRound.model_validate({**DATA, **bad})
