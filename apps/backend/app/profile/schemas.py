import re
from datetime import UTC, date, datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator, model_validator

Name = Annotated[str, Field(min_length=1, max_length=160)]
Description = Annotated[str, Field(min_length=1, max_length=4000)]
Revision = Annotated[int, Field(strict=True, ge=0, le=2147483647)]
Collection = Literal[
    "skills", "projects", "education", "experiences", "certifications", "achievements"
]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, hide_input_in_errors=True)

    @field_validator("*", mode="before")
    @classmethod
    def clean(cls, value):
        if isinstance(value, str) and "\x00" in value:
            raise ValueError("Invalid character")
        return value


class Basics(Input):
    display_name: Name
    summary: str = Field(max_length=4000)
    roles: list[Name] = Field(max_length=12)
    interests: list[Name] = Field(max_length=12)
    locations: list[Name] = Field(max_length=12)

    @field_validator("roles", "interests", "locations")
    @classmethod
    def distinct(cls, values):
        if len({v.casefold() for v in values}) != len(values) or any("\x00" in v for v in values):
            raise ValueError("Use distinct entries")
        return values


class SaveProfile(Basics):
    revision: Revision


class Skill(BaseModel):
    id: UUID
    canonical_name: str
    category: Literal["technical", "soft"]
    aliases: list[str]


class SkillClaim(Input):
    skill_id: UUID
    level: int | None = Field(default=None, strict=True, ge=1, le=5)


class Project(Input):
    name: Name
    status: Literal["completed", "ongoing", "proposed"]
    description: Description
    url: HttpUrl | None = None

    @field_validator("url")
    @classmethod
    def no_credentials(cls, url):
        if url and (url.username or url.password):
            raise ValueError("Remove URL credentials")
        return url


class Dates(Input):
    @field_validator(
        "start_date",
        "end_date",
        "awarded",
        "expires",
        "occurred_on",
        mode="before",
        check_fields=False,
    )
    @classmethod
    def iso_date(cls, value):
        if value is not None and (
            not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value)
        ):
            raise ValueError("Use YYYY-MM-DD")
        return value

    @model_validator(mode="after")
    def ordered(self) -> Self:
        start = getattr(self, "start_date", None) or getattr(self, "awarded", None)
        end = getattr(self, "end_date", None) or getattr(self, "expires", None)
        if start and end and start > end:
            raise ValueError("End precedes start")
        today = datetime.now(UTC).date()
        for key in ("start_date", "awarded", "occurred_on"):
            if (value := getattr(self, key, None)) and value > today:
                raise ValueError("Future claim")
        if isinstance(self, Experience) and end and end > today:
            raise ValueError("Leave ongoing work open")
        return self


class Education(Dates):
    institution: Name
    qualification: Name
    start_date: date | None = None
    end_date: date | None = None


class Experience(Dates):
    employer: Name
    title: Name
    kind: Literal["job", "internship"]
    start_date: date
    end_date: date | None = None
    description: Description


class Certification(Dates):
    name: Name
    issuer: Name
    awarded: date | None = None
    expires: date | None = None


class Achievement(Dates):
    description: Description
    occurred_on: date | None = None


FactInput = SkillClaim | Project | Education | Experience | Certification | Achievement
MODELS = {
    "skills": SkillClaim,
    "projects": Project,
    "education": Education,
    "experiences": Experience,
    "certifications": Certification,
    "achievements": Achievement,
}


class Fact(BaseModel):
    id: UUID
    collection: Collection
    data: FactInput
    source: Literal["manual"] = "manual"
    revision: int
    confirmed_at: datetime | None
    created_at: datetime


class Profile(BaseModel):
    id: UUID | None = None
    revision: int = 0
    display_name: str = ""
    summary: str = ""
    roles: list[str] = []
    interests: list[str] = []
    locations: list[str] = []
    facts: list[Fact] = []
    latest_snapshot: int | None = None


class Confirmation(Input):
    revision: Revision
    fact_ids: list[UUID] = Field(min_length=1, max_length=100)


class Snapshot(BaseModel):
    id: UUID
    number: int
    facts: list[Fact]
    created_at: datetime


class CatalogPage(BaseModel):
    items: list[Skill]
    next_cursor: UUID | None = None


class FactPage(BaseModel):
    items: list[Fact]
    next_cursor: UUID | None = None
