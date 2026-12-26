"""Tests for THEERVU API health routes."""

import pytest
from httpx import ASGITransport, AsyncClient

from theervu.api.application import application


@pytest.mark.asyncio
async def test_health_endpoint_returns_successful_response() -> None:
    """Verify the health endpoint returns the expected service status."""

    transport = ASGITransport(app=application)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "theervu-api",
    }


@pytest.mark.asyncio
async def test_health_endpoint_returns_correlation_id() -> None:
    """Verify that each response includes a correlation ID."""

    transport = ASGITransport(app=application)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        response = await client.get("/health")

    correlation_id = response.headers.get("X-Correlation-ID")

    assert response.status_code == 200
    assert correlation_id is not None
    assert len(correlation_id) == 36


@pytest.mark.asyncio
async def test_separate_requests_receive_different_correlation_ids() -> None:
    """Verify that separate requests receive unique correlation IDs."""

    transport = ASGITransport(app=application)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        first_response = await client.get("/health")
        second_response = await client.get("/health")

    first_id = first_response.headers.get("X-Correlation-ID")
    second_id = second_response.headers.get("X-Correlation-ID")

    assert first_id is not None
    assert second_id is not None
    assert first_id != second_id


@pytest.mark.asyncio
async def test_error_response_uses_same_correlation_id_in_body_and_header() -> None:
    """Verify correlation ID consistency in an error response."""

    transport = ASGITransport(app=application)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        response = await client.get("/route-that-does-not-exist")

    correlation_id = response.headers.get("X-Correlation-ID")

    assert response.status_code == 404
    assert correlation_id is not None
    assert response.json()["error"]["correlation_id"] == correlation_id
