"""Tests for THEERVU API application lifecycle."""

import logging

from fastapi import FastAPI
from fastapi.testclient import TestClient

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
