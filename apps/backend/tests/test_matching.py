from datetime import date
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from app.matching.extract import Catalog, suggest
from app.matching.schemas import Comparison, MatchError, Posting, Review
from app.matching.score import LABEL, compare, minimum, months

CAT = Catalog(
    [
        {
            "id": UUID(int=i),
            "canonical_name": skill,
            "aliases": {"PostgreSQL": ["postgres"], "JavaScript": ["js"]}.get(skill, []),
        }
        for i, skill in enumerate(
            ["Python", "SQL", "Docker", "JavaScript", "Java", "C", "C++", "C#", "PostgreSQL"], 1
        )
    ]
)
TODAY = date(2026, 12, 1)
POST = "Title: Analyst\nRequired: Python and SQL\nPreferred: Docker"


def job(source):
    title, company, reqs, warnings = suggest(source, CAT)
    CAT.validate(source, reqs)
    return SimpleNamespace(
        title=title, company=company, text=source, requirements=reqs, warnings=warnings
    )


def fact(collection, **fields):
    return dict(id=uuid4(), collection=collection, confirmed_at="2026-11-20", data=fields)


def test_worked_example_and_upload():
    python = fact("skills", skill_id=UUID(int=1))
    project = fact("projects", name="Reporting", description="Built a SQL report", status="ongoing")
    facts = [python, project]
    one = {python["id"]}
    both = one | {project["id"]}
    result = compare(job(POST), facts, one, CAT, TODAY)
    assert result.weight == 65 and result.skills_score == result.score == 38.46
    assert result.label == LABEL
    assert [f.status for f in result.findings] == ["covered", "omitted", "missing"]
    assert compare(job(POST), facts, both, CAT, TODAY).score == 76.92
    uploaded = compare(job(POST), facts, both, CAT, TODAY, "Python and Docker")
    assert uploaded.score == 38.46 and uploaded.findings[-1].status == "unverified"
    assert uploaded.findings[1].evidence[0].id == project["id"]
    assert "ongoing" in uploaded.findings[1].evidence[0].detail


def test_exact_tokens_aliases_and_unicode():
    src = "🎓 Required: JavaScript, C++, C#, Postgres, js. Preferred: PostgreSQL"
    post = job(src)
    assert [r.text for r in post.requirements] == [
        "JavaScript",
        "C++",
        "C#",
        "Postgres",
        "js",
        "PostgreSQL",
    ]
    result = compare(post, [], set(), CAT, TODAY)
    assert result.components[0].total == 4 and result.components[1].total == 0
    assert result.warnings and result.score == 0
    assert all(src[slice(*r.span)] == r.text for r in post.requirements)
    assert not CAT.terms("myJava SQLAlchemy")


def test_proposed_unconfirmed_and_no_denominator():
    plan = fact("projects", name="SQL", description="Python", status="proposed")
    unconfirmed = {**fact("skills", skill_id=UUID(int=1)), "confirmed_at": None}
    result = compare(job(POST), [plan, unconfirmed], {plan["id"], unconfirmed["id"]}, CAT, TODAY)
    assert result.score == 0
    empty = compare(job("Python or Java\nLocation: Remote\nVisa required"), [], set(), CAT, TODAY)
    assert empty.score is None and empty.weight == 0 and empty.warnings
    assert all(f.status == "unknown" for f in empty.findings)


@pytest.mark.parametrize(
    "text,expected",
    [
        ("2+ years", 24),
        ("18 months", 18),
        ("3-5 years", None),
        ("up to 5 years", None),
        ("1.5 years", None),
        ("experience required", None),
        ("3 years or 5 years", None),
    ],
)
def test_minimum(text, expected):
    assert minimum(text) == expected


def test_intervals_and_all_components():
    start = date(2025, 12, 1)
    mid = date(2026, 6, 1)
    assert months([(start, mid), (mid, None), (start, None)], TODAY) == 12
    assert months([(date(2026, 11, 2), None)], TODAY) == 0
    post = job(POST + "\nRequired:\n2 years experience\nProjects: Dashboard\nKeywords: analytics")
    facts = [
        fact(
            "experiences",
            kind="internship",
            start_date=str(start),
            end_date=None,
            title="Analyst",
            employer="Example",
            description="Python",
        ),
        fact("projects", name="Dashboard", status="completed", description="analytics"),
    ]
    result = compare(post, facts, {f["id"] for f in facts}, CAT, TODAY)
    assert [c.covered for c in result.components] == [1, 0, 12, 1, 1]
    assert result.score == 52.5 and result.skills_score == 38.46 and result.weight == 100


def test_integrity_and_source_checks():
    row = job(POST).requirements[0]
    for changed in (
        {"span": (0, 6)},
        {"skill_id": uuid4()},
        {"category": "keyword", "skill_id": None},
    ):
        with pytest.raises(MatchError):
            CAT.validate(POST, [row.model_copy(update=changed)])
    for value in ("  ", "x" * 50001, "\x00"):
        with pytest.raises(ValidationError):
            Posting(text=value)
    with pytest.raises(ValidationError):
        Review(title="x", requirements=[], confirm="true")
    key = uuid4()
    for extra in (dict(score=100), dict(document_id=key), dict(fact_ids=[key, key])):
        with pytest.raises(ValidationError):
            Comparison(**{"job_id": key, "snapshot_id": key, "fact_ids": [key], **extra})
