"""Job-specific practice prompts and transparent, local answer-structure checks."""

import re
from datetime import datetime
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from app.matching.schemas import missing, stale
from app.profile.schemas import Input

Difficulty = Literal["easy", "medium", "hard"]
Topic = Literal["technical", "behavioral", "hr", "project"]
Category = Literal["technical", "behavioral", "hr", "project", "mixed"]
RUBRIC = "structure-v1"


class StartPractice(Input):
    job_id: UUID
    difficulty: Difficulty
    category: Category


class SubmitAnswer(Input):
    question_id: UUID
    answer: str = Field(min_length=1, max_length=4000, pattern=r"\S")


class Signal(BaseModel):
    label: str
    example: str | None
    tip: str


class PracticeQuestion(BaseModel):
    id: UUID
    category: Topic
    prompt: str
    focus: str
    source: Literal["requirement", "title"]
    answer: str | None = None
    feedback: list[Signal] | None = None


class PracticeSummary(BaseModel):
    id: UUID
    job_id: UUID
    title: str
    company: str | None
    number: int
    category: Category
    difficulty: Difficulty
    revision: int
    total: int
    created_at: datetime
    ended_at: datetime | None
    rubric: str


class PracticeSession(PracticeSummary):
    questions: list[PracticeQuestion]
    plan: list[str]


PROMPTS = {
    "technical": (
        "Explain {focus} to a new teammate. How would you check that it works?",
        "A workflow involving {focus} starts producing inconsistent results. How would you isolate the cause?",
        "Design a small solution involving {focus}. How would you test its most fragile assumption?",
    ),
    "behavioral": (
        "Describe a disagreement about {focus}. What did you do and what happened?",
        "Tell me about a time you had to learn something related to {focus} under pressure.",
        "Describe how you would handle conflicting priorities while working on {focus}.",
    ),
    "hr": (
        "What attracts you to this role, particularly the work around {focus}?",
        "Which part of {focus} would you need to learn first, and how would you approach it?",
        "How would you explain the value of {focus} to someone outside the team?",
    ),
    "project": (
        "Describe a project related to {focus}. What was your contribution and what did you verify?",
        "Walk through a design decision involving {focus}. How did you measure the outcome?",
        "If you revisited a project involving {focus}, what would you change and how would you validate it?",
    ),
}
CHALLENGE = {
    "easy": "Give a concrete example.",
    "medium": "Explain why you chose your approach and give an example.",
    "hard": "Give an example, justify your choice and compare an alternative or trade-off.",
}


def questions(job, data):
    # Keep the employer's wording and prefer required skills over optional topics.
    rows = sorted(
        (
            r
            for r in job["requirements"]
            if r["category"] in ("skill", "project", "responsibility", "keyword")
        ),
        key=lambda r: (
            r["priority"] != "required",
            r["category"] != "skill",
            r["priority"] == "unknown",
        ),
    )
    topics = list(dict.fromkeys(r["text"] for r in rows if r["text"].strip()))
    categories = list(PROMPTS) if data.category == "mixed" else [data.category] * 3
    result = []
    for i, category in enumerate(categories):
        focus = topics[i % len(topics)] if topics else job["title"]
        template = PROMPTS[category][0 if data.category == "mixed" else i]
        result.append(
            PracticeQuestion(
                id=uuid4(),
                category=category,
                focus=focus,
                source="requirement" if topics else "title",
                prompt=template.format(focus="“" + focus + "”") + " " + CHALLENGE[data.difficulty],
            )
        )
    return result


CHECKS = {
    "example": (
        "Example",
        r"for example|for instance|such as|in my|in a|on a|when i",
        "Give a specific example from coursework or clearly label a hypothetical case.",
    ),
    "reason": (
        "Reasoning",
        r"because|so that|therefore|since|in order to",
        "Explain why the choice addresses the problem.",
    ),
    "trade": (
        "Trade-off",
        r"trade[ -]?offs?|instead of|whereas|alternative|versus|compared (?:with|to)|at the cost of",
        "Compare an alternative and name one downside of your choice.",
    ),
    "verify": (
        "Verification",
        r"test(?:s|ed|ing)?|check(?:s|ed|ing)?|verif(?:y|ied|ication)|validat(?:e|ed|ion)|measur(?:e|ed|ing)|benchmark(?:ed)?",
        "Describe a test, expected output and failure case.",
    ),
    "action": (
        "Personal action",
        r"i (?:would |will )?(?:ask|build|built|creat|implement|design|chang|test|lead|led|propos|listen|discuss|explain|organize|wrote|write|develop|help|resolv|fix|choos|chose|use|learn|work|run|ran|compar|debug|review|made|did)\w*",
        "Identify your own action or say what you would do.",
    ),
    "outcome": (
        "Outcome",
        r"result(?:ed|s)?|outcome|learned|improv(?:e|ed|ement)|reduced|increased|resolved|achieved|as a result",
        "Describe an observable outcome or what you learned. Use only real metrics.",
    ),
    "motivation": (
        "Role connection",
        r"role|team|company|interested|motivated|excited|career|goal|opportunity",
        "Connect your motivation to a responsibility in the role.",
    ),
}
BY_TOPIC = {
    "technical": ["verify"],
    "behavioral": ["action", "outcome"],
    "project": ["action", "verify"],
    "hr": ["motivation"],
}


def evaluate(question, difficulty, answer):
    keys = ["example", *BY_TOPIC[question.category]]
    if difficulty != "easy":
        keys.append("reason")
    if difficulty == "hard":
        keys.append("trade")
    feedback = []
    for key in keys:
        label, pattern, tip = CHECKS[key]
        hit = re.search(r"\b(?:" + pattern + r")\b", answer, re.I)
        feedback.append(Signal(label=label, example=hit[0] if hit else None, tip=tip))
    return feedback


def submit(session, data):
    question = next((q for q in session.questions if q.id == data.question_id), None)
    if question is None:
        raise missing()
    if question.answer is not None:
        if question.answer == data.answer:
            return False
        raise stale()
    if session.questions[session.revision - 1].id != question.id:
        raise stale()
    question.answer = data.answer
    question.feedback = evaluate(question, session.difficulty, data.answer)
    return True


def preparation(questions):
    tips = {}
    for q in questions:
        for signal in q.feedback or []:
            if signal.example is None:
                tips.setdefault(signal.label, f"{q.category.upper()} · {q.focus} — {signal.tip}")
    if tips:
        return list(tips.values())
    if any(q.answer for q in questions):
        return [
            "Review the facts and technical accuracy yourself, then rehearse the answer aloud in 90 seconds."
        ]
    return []
