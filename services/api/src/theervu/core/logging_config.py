"""Structured JSON logging configuration for THEERVU."""

import json
import logging
from datetime import UTC, datetime
from typing import Any

from theervu.core.app_config import application_settings


class JsonLogFormatter(logging.Formatter):
    """Format log records as structured JSON."""

    def format(self, record: logging.LogRecord) -> str:
        """Convert a log record into a JSON string."""

        log_entry: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "environment": application_settings.environment,
            "service": "theervu-api",
            "message": record.getMessage(),
        }

        for field in ("correlation_id", "duration_ms", "status_code"):
            value = getattr(record, field, None)
            if value is not None:
                log_entry[field] = value

        if record.exc_info and record.exc_info[0]:
            log_entry["exception_type"] = record.exc_info[0].__name__

        return json.dumps(log_entry, ensure_ascii=False)


def configure_logging() -> None:
    """Configure THEERVU application logging."""

    application_logger = logging.getLogger("theervu")
    application_logger.setLevel(logging.INFO)
    application_logger.propagate = False

    if not application_logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonLogFormatter())
        application_logger.addHandler(handler)

    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
