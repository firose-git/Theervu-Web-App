"""Application settings for the THEERVU API."""

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[5]
ENVIRONMENT_FILE = PROJECT_ROOT / ".env"


class ApplicationSettings(BaseSettings):
    """Centralised settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=ENVIRONMENT_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    application_name: str = "THEERVU API"
    application_version: str = "0.1.0"

    environment: Literal[
        "development",
        "testing",
        "production",
    ] = Field(
        default="development",
        validation_alias="APP_ENV",
    )

    api_prefix: str = "/api/v1"


application_settings = ApplicationSettings()
