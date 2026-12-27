"""Tests for THEERVU API request logging."""

import json
import logging

import pytest
from httpx import ASGITransport, AsyncClient

from theervu.api.application import application
from theervu.core.logging_config import JsonLogFormatter


@pytest.mark.asyncio
async def test_health_request_emits_structured_log(caplog) -> None:
    """Verify that a successful request produces a structured JSON log."""

    caplog.set_level(logging.INFO, logger="theervu.api.requests")

    transport = ASGITransport(app=application)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        response = await client.get("/health/live")

    request_records = [
        record
        for record in caplog.records
        if record.name == "theervu.api.requests" and record.getMessage() == "Request completed"
    ]

    assert response.status_code == 200
    assert len(request_records) == 1

    record = request_records[0]
    formatted_log = JsonLogFormatter().format(record)
    log_entry = json.loads(formatted_log)

    assert log_entry["level"] == "INFO"
    assert log_entry["service"] == "theervu-api"
    assert log_entry["message"] == "Request completed"
    assert log_entry["correlation_id"] == response.headers["X-Correlation-ID"]
    assert log_entry["duration_ms"] >= 0
    assert log_entry["status_code"] == 200
    assert "timestamp" in log_entry
    assert "environment" in log_entry
