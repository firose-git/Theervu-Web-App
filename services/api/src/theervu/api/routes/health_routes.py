"""Operational health-check and root discovery routes for the THEERVU API."""

from __future__ import annotations

from fastapi import APIRouter, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

health_router = APIRouter(tags=["Health"])


@health_router.get("/")
async def get_api_root() -> dict[str, str]:
    """Provide a helpful JSON response on / instead of 404 when visited directly."""

    return {
        "service": "theervu-api",
        "status": "ok",
        "docs": "/docs",
        "health": "/health/ready",
        "api_prefix": "/api/v1",
        "frontend_note": "Open the Next.js web app at http://localhost:3000",
    }


@health_router.get("/favicon.ico", include_in_schema=False)
async def get_favicon() -> Response:
    """Return 204 No Content for browser favicon requests to /."""

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@health_router.get("/health/live")
async def get_liveness() -> dict[str, str]:
    """Confirm that the API process is running."""

    return {
        "status": "ok",
        "service": "theervu-api",
        "check": "liveness",
    }


@health_router.get("/health/ready", response_model=None)
async def get_readiness(request: Request) -> dict[str, str] | JSONResponse:
    """Confirm API readiness and active database persistence mode."""

    database_engine: AsyncEngine | None = getattr(request.app.state, "database_engine", None)
    if database_engine is None:
        return {
            "status": "ok",
            "service": "theervu-api",
            "check": "readiness",
            "persistence_mode": "local_sqlite_fallback",
            "database": "not_configured",
        }

    try:
        async with database_engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "degraded",
                "service": "theervu-api",
                "check": "readiness",
                "persistence_mode": "postgresql",
                "database": "unreachable",
            },
        )

    return {
        "status": "ok",
        "service": "theervu-api",
        "check": "readiness",
        "persistence_mode": "postgresql",
        "database": "connected",
    }
