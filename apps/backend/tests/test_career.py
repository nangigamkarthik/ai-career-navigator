from itertools import combinations
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.career import PATHS, PathSelection, compare
from app.matching.schemas import MatchError


def selection(*ids):
    return PathSelection(snapshot_id=uuid4(), path_ids=ids)


def test_each_pair_and_fact_reference():
    assert len(PATHS) == 9
    catalog = []
    facts = []
    current = []
    for name in sorted({skill for entry in PATHS.values() for skill in entry.skills}):
        key = uuid4()
        id = uuid4()
        catalog.append({"id": key, "canonical_name": name})
        facts.append(
            dict(id=str(id), collection="skills", data=dict(skill_id=str(key)), confirmed_at=True)
        )
        current.append(
            SimpleNamespace(
                id=id, collection="skills", data=SimpleNamespace(skill_id=key), confirmed_at=True
            )
        )
    for pair in combinations(PATHS, 2):
        result = compare(selection(*pair), SimpleNamespace(number=2, facts=facts), current, catalog)
        assert tuple(p.path_id for p in result.paths) == pair
        for p in result.paths:
            assert len(set(p.skills)) == len(p.skills) == 5
            assert p.estimate == 100 and not p.gaps
            assert all(e.fact_id for e in p.evidence)
    current[0].confirmed_at = None
    with pytest.raises(MatchError) as exc:
        compare(
            selection("backend", "analytics"),
            SimpleNamespace(number=2, facts=facts),
            current,
            catalog,
        )
    assert exc.value.status == 409


def test_project_mention_is_not_skill_credit():
    snap = SimpleNamespace(
        number=1, facts=[dict(collection="projects", data={"description": "Python and SQL"})]
    )
    result = compare(selection("backend", "data"), snap, [], [])
    assert all(p.estimate is None and len(p.gaps) == 5 for p in result.paths)


@pytest.mark.parametrize(
    "ids", [("backend",), ("data", "data"), ("cloud", "invalid"), ("data", "cloud", "backend")]
)
def test_invalid_selections(ids):
    with pytest.raises(ValidationError):
        selection(*ids)
