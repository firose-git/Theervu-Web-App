"""Standardised exception handling for the THEERVU API."""

from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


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
    exception: StarletteHTTPException,
) -> JSONResponse:
    """Convert HTTP exceptions into the standard error structure."""

    status_messages = {
        400: ("BAD_REQUEST", "The request could not be processed."),
        401: ("UNAUTHENTICATED", "Authentication is required."),
        403: ("FORBIDDEN", "You are not allowed to perform this action."),
        404: ("RESOURCE_NOT_FOUND", "The requested resource was not found."),
        405: ("METHOD_NOT_ALLOWED", "This request method is not allowed."),
        409: ("RESOURCE_CONFLICT", "The request conflicts with the current resource state."),
        429: ("RATE_LIMITED", "Too many requests. Please try again later."),
    }

    code, message = status_messages.get(
        exception.status_code,
        ("HTTP_ERROR", "The request could not be completed."),
    )

    return create_error_response(
        request,
        status_code=exception.status_code,
        code=code,
        message=message,
    )


async def handle_validation_exception(
    request: Request,
    exception: RequestValidationError,
) -> JSONResponse:
    """Return a safe response for invalid request data."""

    return create_error_response(
        request,
        status_code=422,
        code="REQUEST_VALIDATION_FAILED",
        message="The request contains invalid or missing information.",
    )


async def handle_unexpected_exception(
    request: Request,
    exception: Exception,
) -> JSONResponse:
    """Return a safe response without exposing internal exception details."""

    return create_error_response(
        request,
        status_code=500,
        code="INTERNAL_SERVER_ERROR",
        message="An unexpected error occurred. Please try again later.",
        retryable=False,
    )


def register_exception_handlers(application: FastAPI) -> None:
    """Register the standard THEERVU API exception handlers."""

    application.add_exception_handler(
        HTTPException,
        handle_http_exception,
    )
    application.add_exception_handler(
        StarletteHTTPException,
        handle_http_exception,
    )
    application.add_exception_handler(
        RequestValidationError,
        handle_validation_exception,
    )
    application.add_exception_handler(
        Exception,
        handle_unexpected_exception,
    )
