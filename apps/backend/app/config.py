import os
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr
from sqlalchemy import URL


class Settings(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)
    password: SecretStr = Field(min_length=24, max_length=128)
    access_key: SecretStr = Field(min_length=32)
    csrf_key: SecretStr = Field(min_length=32)
    loopback_http: bool = False
    timeout: float = Field(default=1.5, ge=0.1, le=1.8)
    web_port: int = Field(default=3210, ge=1, le=65535)
    log_level: Literal["warning", "info", "error"] = "info"

    @classmethod
    def load(cls) -> "Settings":
        return cls.model_validate(
            {
                "password": os.environ.get("APP_PASSWORD"),
                "access_key": os.environ.get("ACCESS_KEY"),
                "csrf_key": os.environ.get("CSRF_KEY"),
                "loopback_http": os.getenv("LOOPBACK_HTTP", "false"),
                "timeout": os.getenv("PROBE_TIMEOUT", "1.5"),
                "web_port": os.getenv("WEB_PORT", "3210"),
                "log_level": os.getenv("LOG_LEVEL", "info"),
            }
        )


def database_url(user: str, password: str) -> URL:
    return URL.create(
        "postgresql+psycopg", username=user, password=password, host="db", database="navigator"
    )
