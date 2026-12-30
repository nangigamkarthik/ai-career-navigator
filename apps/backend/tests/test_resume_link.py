from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.tracker import ResumeLink


def test_explicit_link_or_unlink():
    version = uuid4()
    for value in (version, None):
        request = ResumeLink.model_validate({"version_id": value, "revision": 1})
        assert request.version_id == value


@pytest.mark.parametrize(
    "body",
    [
        {"revision": 1},
        {"version_id": None},
        {"revision": True, "version_id": None},
        {"revision": 0, "version_id": None},
        {"revision": 1, "version_id": "draft"},
        {"revision": 1, "version_id": None, "owner_id": str(uuid4())},
        {"revision": 1, "version_id": None, "status": "applied"},
    ],
)
def test_link_rejects_ambiguous_input(body):
    with pytest.raises(ValidationError):
        ResumeLink.model_validate(body)
