"""Tests for THEERVU structured JSON logging."""

import json
import logging
from datetime import datetime

from theervu.core.app_config import application_settings
from theervu.core.logging_config import JsonLogFormatter


def test_json_log_contains_required_fields() -> None:
    """Verify that every log entry contains the required fields."""

    record = logging.LogRecord(
        name="theervu.api",
        level=logging.INFO,
        pathname=__file__,
        lineno=10,
        msg="Request completed",
        args=(),
        exc_info=None,
    )

    formatted = JsonLogFormatter().format(record)
    log_entry = json.loads(formatted)

    assert log_entry["level"] == "INFO"
    assert log_entry["environment"] == application_settings.environment
    assert log_entry["service"] == "theervu-api"
    assert log_entry["message"] == "Request completed"

    timestamp = datetime.fromisoformat(log_entry["timestamp"])
    assert timestamp.tzinfo is not None


def test_json_log_includes_request_metadata() -> None:
    """Verify that request metadata is included in JSON logs."""

    record = logging.LogRecord(
        name="theervu.api.requests",
        level=logging.INFO,
        pathname=__file__,
        lineno=20,
        msg="Request completed",
        args=(),
        exc_info=None,
    )

    record.correlation_id = "test-correlation-id"
    record.duration_ms = 12.5
    record.status_code = 200

    formatted = JsonLogFormatter().format(record)
    log_entry = json.loads(formatted)

    assert log_entry["correlation_id"] == "test-correlation-id"
    assert log_entry["duration_ms"] == 12.5
    assert log_entry["status_code"] == 200


def test_json_log_does_not_add_unapproved_record_fields() -> None:
    """Verify arbitrary record attributes are not copied into JSON logs."""

    record = logging.LogRecord(
        name="theervu.api",
        level=logging.INFO,
        pathname=__file__,
        lineno=30,
        msg="Request completed",
        args=(),
        exc_info=None,
    )

    record.password = "sensitive-test-value"
    record.authorization = "sensitive-token"

    formatted = JsonLogFormatter().format(record)
    log_entry = json.loads(formatted)

    assert "password" not in log_entry
    assert "authorization" not in log_entry
    assert "sensitive-test-value" not in formatted
    assert "sensitive-token" not in formatted
