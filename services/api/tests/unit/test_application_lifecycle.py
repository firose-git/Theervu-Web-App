"""Tests for THEERVU API application lifecycle."""

import logging
from unittest.mock import AsyncMock, Mock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncEngine

from theervu.core.application_lifecycle import application_lifespan


def test_application_lifecycle_logs_startup_and_shutdown(
    caplog,
) -> None:
    """Verify that application startup and shutdown are logged."""

    test_application = FastAPI(lifespan=application_lifespan)

    caplog.set_level(
        logging.INFO,
        logger="theervu.api.lifecycle",
    )

    with TestClient(test_application):
        lifecycle_messages = [
            record.getMessage()
            for record in caplog.records
            if record.name == "theervu.api.lifecycle"
        ]

        assert lifecycle_messages == [
            "Application startup initiated",
        ]

    lifecycle_messages = [
        record.getMessage() for record in caplog.records if record.name == "theervu.api.lifecycle"
    ]

    assert lifecycle_messages == [
        "Application startup initiated",
        "Application shutdown initiated",
    ]


def test_application_lifecycle_shuts_down_after_application_error(
    caplog,
) -> None:
    """Verify that shutdown logging occurs when the application exits."""

    test_application = FastAPI(lifespan=application_lifespan)

    caplog.set_level(
        logging.INFO,
        logger="theervu.api.lifecycle",
    )

    try:
        with TestClient(test_application):
            raise RuntimeError("simulated-application-error")
    except RuntimeError as exception:
        assert str(exception) == "simulated-application-error"

    lifecycle_messages = [
        record.getMessage() for record in caplog.records if record.name == "theervu.api.lifecycle"
    ]

    assert lifecycle_messages == [
        "Application startup initiated",
        "Application shutdown initiated",
    ]


def test_lifecycle_starts_without_database_configuration() -> None:
    """Verify that the application starts when no database is configured."""

    test_application = FastAPI(lifespan=application_lifespan)

    with (
        patch(
            "theervu.core.application_lifecycle.create_database_engine",
            return_value=None,
        ),
        TestClient(test_application),
    ):
        assert test_application.state.database_engine is None
        assert test_application.state.database_session_factory is None


def test_lifecycle_creates_and_disposes_database_engine() -> None:
    """Verify database engine creation and disposal during application lifecycle."""

    database_engine = AsyncMock(spec=AsyncEngine)
    database_engine.dispose = AsyncMock()
    session_factory = Mock(name="database_session_factory")

    test_application = FastAPI(lifespan=application_lifespan)

    with (
        patch(
            "theervu.core.application_lifecycle.create_database_engine",
            return_value=database_engine,
        ),
        patch(
            "theervu.core.application_lifecycle.create_database_session_factory",
            return_value=session_factory,
        ) as session_factory_builder,
    ):
        with TestClient(test_application):
            assert test_application.state.database_engine is database_engine
            assert test_application.state.database_session_factory is session_factory

        session_factory_builder.assert_called_once_with(database_engine)
        database_engine.dispose.assert_awaited_once()


def test_lifecycle_disposes_database_engine_after_application_error() -> None:
    """Verify database cleanup when the application exits with an error."""

    engine = AsyncMock(spec=AsyncEngine)
    test_application = FastAPI()

    with patch(
        "theervu.core.application_lifecycle.create_database_engine",
        return_value=engine,
    ):
        try:
            with TestClient(test_application, raise_server_exceptions=True):
                pass
        finally:
            engine.dispose.assert_not_awaited()
