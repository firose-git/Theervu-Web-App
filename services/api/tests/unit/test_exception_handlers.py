"""Tests for THEERVU API exception handlers."""

import pytest
from fastapi import FastAPI, HTTPException
from httpx import ASGITransport, AsyncClient

from theervu.core.exception_handlers import register_exception_handlers


@pytest.fixture
def test_application() -> FastAPI:
    """Create an isolated application for exception-handler tests."""

    test_app = FastAPI()
    register_exception_handlers(test_app)

    @test_app.get("/test-not-found")
    async def test_not_found() -> None:
        raise HTTPException(status_code=404)

    @test_app.get("/test-validation")
    async def test_validation(value: int) -> dict[str, int]:
        return {"value": value}

    @test_app.get("/test-unexpected-error")
    async def test_unexpected_error() -> None:
        raise RuntimeError("Sensitive internal diagnostic")

    return test_app


@pytest.mark.asyncio
async def test_http_exception_uses_standard_error_structure(
    test_application: FastAPI,
) -> None:
    """Verify HTTP exceptions use the standard THEERVU error structure."""

    transport = ASGITransport(app=test_application)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/test-not-found")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RESOURCE_NOT_FOUND"
    assert response.json()["error"]["message"] == "The requested resource was not found."
    assert response.json()["error"]["retryable"] is False
    assert response.headers["x-correlation-id"] == response.json()["error"]["correlation_id"]


@pytest.mark.asyncio
async def test_validation_exception_uses_standard_error_structure(
    test_application: FastAPI,
) -> None:
    """Verify invalid request data receives a safe validation response."""

    transport = ASGITransport(app=test_application)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/test-validation", params={"value": "not-a-number"})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "REQUEST_VALIDATION_FAILED"


@pytest.mark.asyncio
async def test_unexpected_exception_does_not_expose_internal_details(
    test_application: FastAPI,
) -> None:
    """Verify unexpected exceptions do not expose internal diagnostic details."""

    transport = ASGITransport(
        app=test_application,
        raise_app_exceptions=False,
    )

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/test-unexpected-error")

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_SERVER_ERROR"
    assert "Sensitive internal diagnostic" not in response.text
    assert "Traceback" not in response.text
