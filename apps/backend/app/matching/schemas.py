from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, Field, StrictBool, model_validator

from app.profile.schemas import Input, Name, Revision

Category = Literal[
    "skill",
    "experience",
    "project",
    "keyword",
    "education",
    "location",
    "eligibility",
    "responsibility",
]
Priority = Literal["required", "preferred", "unknown"]
Offset = Annotated[int, Field(strict=True, ge=0, le=50000)]


class Posting(Input):
    text: str = Field(min_length=1, max_length=50000)


class Requirement(Input):
    category: Category
    priority: Priority
    text: str = Field(min_length=1, max_length=500)
    span: tuple[Offset, Offset]
    skill_id: UUID | None = None


class Review(Input):
    title: Name
    company: Name | None = None
    requirements: list[Requirement] = Field(max_length=100)
    confirm: StrictBool


class JobSummary(BaseModel):
    id: UUID
    number: int
    title: str
    company: str | None
    confirmed: bool
    created_at: datetime


class Job(JobSummary):
    text: str
    requirements: list[Requirement]
    warnings: list[str]


class Evidence(BaseModel):
    id: UUID
    collection: str
    label: str
    detail: str


class Comparison(Input):
    job_id: UUID
    snapshot_id: UUID
    fact_ids: list[UUID] = Field(min_length=1, max_length=100)
    document_id: UUID | None = None
    document_revision: Revision | None = None

    @model_validator(mode="after")
    def validate_inputs(self):
        if (self.document_id is None) != (self.document_revision is None) or len(
            set(self.fact_ids)
        ) != len(self.fact_ids):
            raise ValueError("Check comparison inputs")
        return self


class Component(BaseModel):
    name: str
    weight: int
    covered: int
    total: int
    reason: str | None = None


class Finding(BaseModel):
    term: str
    category: Category
    priority: Priority
    status: Literal[
        "covered",
        "omitted",
        "unverified",
        "missing",
        "unknown",
        "met",
        "possible mismatch",
        "partial",
    ]
    source: str
    evidence: list[Evidence] = []
    advice: str


class MatchSummary(BaseModel):
    id: UUID
    job_id: UUID
    title: str
    number: int
    evaluated_on: date
    score: float | None
    policy: str
    created_at: datetime


class Breakdown(BaseModel):
    score: float | None
    skills_score: float | None
    weight: int
    components: list[Component]
    findings: list[Finding]
    warnings: list[str]
    label: str


class Match(MatchSummary, Breakdown):
    inputs: Comparison
    snapshot_number: int


class Workspace(BaseModel):
    jobs: list[JobSummary]
    matches: list[MatchSummary]
    snapshot_id: UUID | None
    snapshot_number: int | None
    facts: list[Evidence]


class MatchError(Exception):
    def __init__(self, status, code):
        self.status, self.code = status, code


def missing():
    return MatchError(404, "input_missing")


def stale():
    return MatchError(409, "stale_input")
