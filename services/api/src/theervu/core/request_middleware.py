"""Request middleware for THEERVU API."""

import logging
from time import perf_counter
from uuid import uuid4

from starlette.middleware.base import RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

request_logger = logging.getLogger("theervu.api.requests")


async def add_correlation_id(
    request: Request,
    call_next: RequestResponseEndpoint,
) -> Response:
    """Attach a correlation ID and log safe request metadata."""

    correlation_id = str(uuid4())
    request.state.correlation_id = correlation_id

    start_time = perf_counter()

    try:
        response = await call_next(request)
    except Exception:
        duration_ms = round((perf_counter() - start_time) * 1000, 2)

        request_logger.exception(
            "Request processing failed",
            extra={
                "correlation_id": correlation_id,
                "duration_ms": duration_ms,
                "status_code": 500,
            },
        )
        raise

    duration_ms = round((perf_counter() - start_time) * 1000, 2)
    response.headers["X-Correlation-ID"] = correlation_id

    request_logger.info(
        "Request completed",
        extra={
            "correlation_id": correlation_id,
            "duration_ms": duration_ms,
            "status_code": response.status_code,
        },
    )

    return response
