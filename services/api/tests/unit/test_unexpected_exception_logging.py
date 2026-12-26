"""Tests for unexpected exception logging in the THEERVU API."""

import json
import logging

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from theervu.core.exception_handlers import register_exception_handlers
from theervu.core.logging_config import JsonLogFormatter
from theervu.core.request_middleware import add_correlation_id


@pytest.mark.asyncio
async def test_unexpected_exception_is_logged_and_returns_safe_response(
    caplog,
) -> None:
    """Verify unexpected exceptions are logged without exposing details to clients."""

    test_application = FastAPI()

    register_exception_handlers(test_application)
    test_application.middleware("http")(add_correlation_id)

    @test_application.get("/test-unexpected-error")
    async def trigger_unexpected_exception() -> None:
        raise RuntimeError("internal-test-error-detail")

    caplog.set_level(
        logging.ERROR,
        logger="theervu.api.requests",
    )

    transport = ASGITransport(
        app=test_application,
        raise_app_exceptions=False,
    )

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        response = await client.get("/test-unexpected-error")

    error_records = [
        record
        for record in caplog.records
        if record.name == "theervu.api.requests"
        and record.getMessage() == "Request processing failed"
    ]

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_SERVER_ERROR"
    assert response.json()["error"]["retryable"] is False

    correlation_id = response.headers["X-Correlation-ID"]

    assert response.json()["error"]["correlation_id"] == correlation_id
    assert len(error_records) == 1

    record = error_records[0]
    formatted_log = JsonLogFormatter().format(record)
    log_entry = json.loads(formatted_log)

    assert log_entry["level"] == "ERROR"
    assert log_entry["message"] == "Request processing failed"
    assert log_entry["correlation_id"] == correlation_id
    assert log_entry["status_code"] == 500
    assert log_entry["duration_ms"] >= 0
    assert log_entry["exception_type"] == "RuntimeError"
    assert "internal-test-error-detail" not in formatted_log
    assert "traceback" not in formatted_log.lower()

    assert "internal-test-error-detail" not in response.text
