from uuid import UUID

from email_validator import EmailNotValidError, validate_email
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator


class Registration(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    email: str = Field(max_length=320)
    password: SecretStr = Field(min_length=15, max_length=128, repr=False)

    @field_validator("email")
    @classmethod
    def normalize(cls, value: str) -> str:
        try:
            address = validate_email(
                value.strip(), check_deliverability=False, allow_smtputf8=False
            )
        except EmailNotValidError:
            raise ValueError("Invalid email address") from None
        if not address.ascii_email:
            raise ValueError("Invalid email address")
        return address.ascii_email.lower()


class Account(BaseModel):
    id: UUID
    email: str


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
