"""Standardised exception handling for the THEERVU API."""

from typing import Any
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import Response


def get_correlation_id(request: Request) -> str:
    """Return the request correlation ID, creating one if necessary."""

    return getattr(request.state, "correlation_id", str(uuid4()))


def create_error_response(
    request: Request,
    *,
    status_code: int,
    code: str,
    message: str,
    retryable: bool = False,
) -> JSONResponse:
    """Create the standard THEERVU API error response."""

    correlation_id = get_correlation_id(request)

    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "correlation_id": correlation_id,
                "retryable": retryable,
            }
        },
        headers={"X-Correlation-ID": correlation_id},
    )


async def handle_http_exception(
    request: Request,
    exception: Exception,
) -> Response:
    """Convert HTTP exceptions into the standard error structure."""

    status_code = getattr(exception, "status_code", 500)
    status_messages = {
        400: ("BAD_REQUEST", "The request could not be processed."),
        401: ("UNAUTHENTICATED", "Authentication is required."),
        403: ("FORBIDDEN", "You are not allowed to perform this action."),
        404: ("RESOURCE_NOT_FOUND", "The requested resource was not found."),
        405: ("METHOD_NOT_ALLOWED", "This request method is not allowed."),
        409: ("RESOURCE_CONFLICT", "The request conflicts with the current resource state."),
        429: ("RATE_LIMITED", "Too many requests. Please try again later."),
    }

    detail = getattr(exception, "detail", None)
    if isinstance(detail, dict) and "message" in detail:
        code = str(detail.get("code", "HTTP_ERROR"))
        message = str(detail["message"])
    else:
        code, message = status_messages.get(
            status_code,
            ("HTTP_ERROR", "The request could not be completed."),
        )

    return create_error_response(
        request,
        status_code=status_code,
        code=code,
        message=message,
    )


async def handle_validation_exception(
    request: Request,
    exception: Exception,
) -> Response:
    """Return a safe response for invalid request data."""

    _ = exception
    return create_error_response(
        request,
        status_code=422,
        code="REQUEST_VALIDATION_FAILED",
        message="The request contains invalid or missing information.",
    )


async def handle_unexpected_exception(
    request: Request,
    exception: Exception,
) -> Response:
    """Return a safe response without exposing internal exception details."""

    _ = exception
    return create_error_response(
        request,
        status_code=500,
        code="INTERNAL_SERVER_ERROR",
        message="An unexpected error occurred. Please try again later.",
        retryable=False,
    )


def register_exception_handlers(application: FastAPI) -> None:
    """Register the standard THEERVU API exception handlers."""

    handlers: list[tuple[type[Exception] | int, Any]] = [
        (HTTPException, handle_http_exception),
        (StarletteHTTPException, handle_http_exception),
        (RequestValidationError, handle_validation_exception),
        (Exception, handle_unexpected_exception),
    ]
    for exc_type, handler in handlers:
        application.add_exception_handler(exc_type, handler)
