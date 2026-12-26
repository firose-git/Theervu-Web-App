"""Application settings for the THEERVU API."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ApplicationSettings(BaseSettings):
    """Centralised settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    application_name: str = "THEERVU API"
    application_version: str = "0.1.0"
    environment: str = Field(
        default="development",
        validation_alias="APP_ENV",
    )
    api_prefix: str = "/api/v1"


application_settings = ApplicationSettings()
