from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.profile.schemas import Input

Mode = Literal["rules", "local"]


class RequestDraft(Input):
    match_id: UUID
    template: Literal["classic"]
    mode: Mode


class Decision(Input):
    decision: Literal["accept", "reject"]
    revision: int = Field(strict=True, ge=1, le=2147483647)


class Change(BaseModel):
    id: UUID
    path: str
    original: str
    proposed: str
    fact_ids: list[UUID] = Field(min_length=1)
    reason: str
    decision: Literal["pending", "accept", "reject"] = "pending"


class ChangeSet(BaseModel):
    id: UUID
    match_id: UUID
    revision: int
    state: Literal["review", "approved"] = "review"
    template: Literal["classic"] = "classic"
    prompt_version: str
    mode: Mode
    used: Mode
    warning: str | None
    created_at: datetime
    changes: list[Change]
