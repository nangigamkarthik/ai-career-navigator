from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, SecretStr

from app.identity.schemas import Account, Preferences


class ExportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    password: SecretStr = Field(min_length=15, max_length=128, repr=False)


class JobRef(BaseModel):
    id: UUID
    status: Literal["queued", "running", "succeeded", "failed", "cancelled", "expired"]
    expires_at: datetime | None
    result_url: str | None = None
    error_code: (
        Literal[
            "export_failed",
            "export_cancelled",
            "export_expired",
            "invalid_document",
            "parser_unavailable",
        ]
        | None
    ) = None
    retry_after_seconds: int | None = None


class ExportAccount(Account):
    role: Literal["member", "curator", "evaluator"]
    created_at: datetime


class SavedPreferences(Preferences):
    revision: int


class Archive(BaseModel):
    schema_version: Literal[1] = 1
    exported_at: datetime
    account: ExportAccount
    settings: SavedPreferences
