"""Application settings for the THEERVU API."""

from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[5]
ENVIRONMENT_FILE = PROJECT_ROOT / ".env"


class ApplicationSettings(BaseSettings):
    """Centralised settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=ENVIRONMENT_FILE,
        env_file_encoding="utf-8",
        env_ignore_empty=True,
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

    database_url: SecretStr | None = Field(
        default=None,
        validation_alias="DATABASE_URL",
    )

    session_secret: SecretStr | None = Field(
        default=None,
        validation_alias="SESSION_SECRET",
    )

    admin_email: str | None = Field(
        default=None,
        validation_alias="ADMIN_EMAIL",
    )

    admin_password: SecretStr | None = Field(
        default=None,
        validation_alias="ADMIN_PASSWORD",
    )

    cors_origins: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000",
        validation_alias="CORS_ORIGINS",
    )

    local_database_path: str = Field(
        default=str(PROJECT_ROOT / "services" / "api" / ".data" / "theervu.db"),
        validation_alias="LOCAL_DATABASE_PATH",
    )

    evidence_storage_dir: str = Field(
        default=str(PROJECT_ROOT / "services" / "api" / ".data" / "evidence"),
        validation_alias="EVIDENCE_STORAGE_DIR",
    )

    redis_url: SecretStr | None = Field(
        default=None,
        validation_alias="REDIS_URL",
    )

    llm_provider: str = Field(
        default="none",
        validation_alias="LLM_PROVIDER",
    )

    llm_api_key: SecretStr | None = Field(
        default=None,
        validation_alias="LLM_API_KEY",
    )

    llm_model: str = Field(
        default="",
        validation_alias="LLM_MODEL",
    )

    llm_base_url: str | None = Field(
        default=None,
        validation_alias="LLM_BASE_URL",
    )

    ocr_provider: str = Field(
        default="none",
        validation_alias="OCR_PROVIDER",
    )


application_settings = ApplicationSettings()
