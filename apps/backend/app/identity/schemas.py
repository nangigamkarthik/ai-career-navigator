from typing import Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator, model_validator
from pydantic.json_schema import SkipJsonSchema


class Registration(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    email: str = Field(max_length=320)
    password: SecretStr = Field(min_length=15, max_length=128, repr=False)

    @field_validator("email")
    @classmethod
    def normalize(cls, value: str) -> str:
        from email_validator import EmailNotValidError, validate_email

        try:
            address = validate_email(
                value.strip(), check_deliverability=False, allow_smtputf8=False
            )
        except EmailNotValidError:
            raise ValueError("Invalid email address") from None
        if not address.ascii_email:
            raise ValueError("Invalid email address")
        return address.ascii_email.lower()


class Login(Registration):
    """Use the same canonical email and preserve the submitted password exactly."""


class DeletionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    password: SecretStr = Field(min_length=15, max_length=128, repr=False)
    confirm: Literal[True]

    @field_validator("confirm", mode="before")
    @classmethod
    def explicit_confirmation(cls, value):
        if value is not True:
            raise ValueError("Confirmation required")
        return value


class DeletionAccepted(BaseModel):
    status: Literal["deleting"] = "deleting"


class Account(BaseModel):
    id: UUID
    email: str


Theme = Literal["system", "light", "dark"]
Locale = Literal["en", "en-IN", "en-GB", "en-US"]


class Preferences(BaseModel):
    theme: Theme
    locale: Locale


class PreferencesPatch(BaseModel):
    model_config = ConfigDict(
        extra="forbid", hide_input_in_errors=True, json_schema_extra={"minProperties": 2}
    )
    revision: int = Field(strict=True, ge=1, le=2147483647)
    theme: Theme | SkipJsonSchema[None] = Field(default_factory=lambda: None)
    locale: Locale | SkipJsonSchema[None] = Field(default_factory=lambda: None)

    @model_validator(mode="after")
    def require_changes(self) -> Self:
        changes = self.model_fields_set - {"revision"}
        if not changes or any(getattr(self, key) is None for key in changes):
            raise ValueError("Include at least one non-null preference")
        return self


class Member(Account):
    revision: int = Field(ge=1)
    settings: Preferences


class Bootstrap(BaseModel):
    csrf_token: str = Field(repr=False)


class Grant(Bootstrap):
    access_token: str = Field(repr=False)
    expires_in: int


class FieldError(BaseModel):
    path: str
    code: str


class ErrorDetail(BaseModel):
    code: str
    message: str
    fields: list[FieldError]
    request_id: str


class Problem(BaseModel):
    error: ErrorDetail
