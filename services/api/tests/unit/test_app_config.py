"""Tests for THEERVU API application settings."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from theervu.core.app_config import (
    ENVIRONMENT_FILE,
    PROJECT_ROOT,
    ApplicationSettings,
)


def test_default_environment_is_development(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify that development is the default environment."""

    monkeypatch.delenv("APP_ENV", raising=False)

    settings = ApplicationSettings(_env_file=None)

    assert settings.environment == "development"


@pytest.mark.parametrize(
    "environment",
    ["development", "testing", "production"],
)
def test_supported_environments_are_accepted(
    monkeypatch: pytest.MonkeyPatch,
    environment: str,
) -> None:
    """Verify that all supported environments are accepted."""

    monkeypatch.setenv("APP_ENV", environment)

    settings = ApplicationSettings(_env_file=None)

    assert settings.environment == environment


def test_unsupported_environment_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify that unsupported environments raise validation errors."""

    monkeypatch.setenv("APP_ENV", "staging")

    with pytest.raises(ValidationError):
        ApplicationSettings(_env_file=None)


def test_environment_file_uses_project_root() -> None:
    """Verify that the environment file is resolved from the repository root."""

    expected_project_root = Path(__file__).resolve().parents[4]

    assert PROJECT_ROOT == expected_project_root
    assert ENVIRONMENT_FILE == expected_project_root / ".env"
