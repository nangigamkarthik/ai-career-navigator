from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.practice import StartPractice, SubmitAnswer, evaluate, preparation, questions


@pytest.mark.parametrize("category", ["mixed", "hr", "project", "behavioral", "technical"])
@pytest.mark.parametrize("difficulty", ["easy", "medium", "hard"])
def test_practice(category, difficulty):
    options = StartPractice(job_id=uuid4(), category=category, difficulty=difficulty)
    job = {
        "title": "QA",
        "requirements": [
            {"category": "skill", "priority": "preferred", "text": "Python"},
            {"category": "location", "priority": "required", "text": "London"},
            {"category": "skill", "priority": "required", "text": "SQL"},
        ],
    }
    items = questions(job, options)
    assert len({q.prompt for q in items}) == (4 if category == "mixed" else 3)
    assert items[0].focus == "SQL" and items[1].focus == "Python"
    assert all(q.source == "requirement" and q.focus in q.prompt for q in items)
    assert {q.category for q in items} == (
        {"technical", "behavioral", "hr", "project"} if category == "mixed" else {category}
    )
    assert not preparation(items)
    for q in items:
        q.feedback = evaluate(q, difficulty, "I like nature.")
        assert all(s.example is None for s in q.feedback)
        labels = {s.label for s in q.feedback}
        assert ("Reasoning" in labels) == (difficulty != "easy")
        assert ("Trade-off" in labels) == (difficulty == "hard")
    assert len([t for t in preparation(items) if "specific example" in t]) == 1


def test_structure_cues_are_visible_and_title_fallback_is_labeled():
    options = StartPractice(job_id=uuid4(), category="mixed", difficulty="hard")
    items = questions({"title": "Engineer", "requirements": []}, options)
    for q in items:
        assert q.source == "title" and q.focus == "Engineer"
        q.answer = (
            "For example, I tested it because our team wanted results. An alternative was slower."
        )
        q.feedback = evaluate(q, "hard", q.answer)
        assert all(s.example and s.example in q.answer for s in q.feedback)
    assert "technical accuracy" in preparation(items)[0]


@pytest.mark.parametrize("answer", [" ", "", "x" * 4001, "a\x00b", None])
def test_invalid_answer(answer):
    with pytest.raises(ValidationError):
        SubmitAnswer(question_id=uuid4(), answer=answer)
