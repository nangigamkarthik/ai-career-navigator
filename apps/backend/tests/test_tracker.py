from types import SimpleNamespace
from typing import get_args

import pytest
from pydantic import ValidationError

from app.matching.schemas import MatchError
from app.tracker import Status, Track, Transition, validate_change

STATES = get_args(Status)


@pytest.mark.parametrize("before", STATES)
@pytest.mark.parametrize("after", STATES)
def test_transition_matrix(before, after):
    allowed = {
        "saved": {"applied", "withdrawn"},
        "applied": {"interview", "offer", "rejected", "withdrawn"},
        "interview": {"offer", "withdrawn", "rejected"},
        "offer": {"rejected", "withdrawn"},
    }
    current = SimpleNamespace(status=before, revision=2)
    change = Transition(status=after, revision=2)
    if after in allowed.get(before, set()):
        validate_change(current, change)
    else:
        with pytest.raises(MatchError) as error:
            validate_change(current, change)
        assert error.value.status == 409


def test_stale_and_forged_input():
    with pytest.raises(MatchError):
        validate_change(
            SimpleNamespace(status="saved", revision=2), Transition(status="applied", revision=1)
        )
    for revision in (True, 0, -1, "1"):
        with pytest.raises(ValidationError):
            Transition(status="applied", revision=revision)
    with pytest.raises(ValidationError):
        Transition(status="sent", revision=1)
    with pytest.raises(ValidationError):
        Track.model_validate({"job_id": "1196250d-596b-4a72-afbd-84315b9212fe", "status": "offer"})
