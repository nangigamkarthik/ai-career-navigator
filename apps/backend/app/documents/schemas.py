from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

MAX_BYTES = 5 * 1024 * 1024
MAX_TEXT = 60_000
MAX_SECTIONS = 60
SOCKET = "/run/intake/parser.sock"
MAX_REPLY = 512 * 1024
WarningCode = Literal[
    "no_text", "missing_headings", "duplicate_heading", "empty_section", "partial_scan"
]
Failure = Literal["invalid_document", "parser_unavailable"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class Source(Strict):
    heading: str = Field(min_length=1, max_length=60)
    text: str = Field(max_length=MAX_TEXT)
    span: tuple[int, int]


class Extraction(Strict):
    sections: list[Source] = Field(max_length=MAX_SECTIONS)
    warnings: list[WarningCode] = Field(max_length=5)

    @model_validator(mode="after")
    def check_offsets(self):
        end = 0
        for s in self.sections:
            if not (
                end <= s.span[0] <= s.span[1] <= MAX_TEXT and s.span[1] - s.span[0] == len(s.text)
            ):
                raise ValueError("Invalid source span")
            if "\x00" in s.text + s.heading:
                raise ValueError("Invalid text")
            end = s.span[1]
        if not self.sections and "no_text" not in self.warnings:
            raise ValueError("Missing warning")
        return self


class Corrections(Strict):
    revision: int = Field(strict=True, ge=1, le=2147483647)
    corrections: list[str | None] = Field(min_length=1, max_length=MAX_SECTIONS)

    @model_validator(mode="after")
    def check_size(self):
        values = [v for v in self.corrections if v is not None]
        if sum(map(len, values)) > MAX_TEXT or any("\x00" in v or not v.strip() for v in values):
            raise ValueError("Check corrections")
        return self


class Summary(Strict):
    id: UUID
    kind: Literal["resume"] = "resume"
    format: Literal["pdf", "docx"]
    state: Literal["queued", "running", "succeeded", "failed"]
    revision: int
    created_at: datetime
    error_code: Failure | None


class Section(Source):
    correction: str | None


class Document(Summary):
    sections: list[Section]
    warnings: list[WarningCode]
