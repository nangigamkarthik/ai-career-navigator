from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.career import PATHS
from app.roadmaps import PRACTICE, RESOURCES, CreatePlan, Progress, exercises


@pytest.mark.parametrize("slug", list(PATHS))
def test_study_exercises(slug):
    spec = PATHS[slug]
    assert RESOURCES[slug].startswith("https://")
    for gaps in [spec.skills, spec.skills[1:], []]:
        plan = exercises(SimpleNamespace(path_id=slug, project=spec.project, gaps=gaps))
        assert [label for label, _, _ in plan[:-1]] == [PRACTICE[s] for s in gaps]
        assert len(set(plan)) == len(gaps) + 1
        assert plan[-1] == (spec.project, 6, RESOURCES[slug])
        assert sum(hours for _, hours, _ in plan) == 2 * len(gaps) + 6


@pytest.mark.parametrize(
    "change",
    [
        {"completed": "yes", "revision": 1},
        {"completed": 1, "revision": 2},
        {"completed": True, "revision": 0},
        {"completed": True, "revision": True},
        {"completed": False, "revision": 1, "owner": "other"},
    ],
)
def test_progress_is_strict(change):
    with pytest.raises(ValidationError):
        Progress.model_validate(change)


def test_clients_cannot_author_tasks():
    data = {"path_id": "backend", "snapshot_id": uuid4()}
    assert CreatePlan.model_validate(data).path_id == "backend"
    for forged in ({"resource_url": "file:///tmp"}, {"path_id": "unknown"}, {"tasks": []}):
        with pytest.raises(ValidationError):
            CreatePlan.model_validate({**data, **forged})
