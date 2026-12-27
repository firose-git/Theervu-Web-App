"""Operational health-check routes for the THEERVU API."""

from fastapi import APIRouter

health_router = APIRouter(tags=["Health"])


@health_router.get("/health/live")
async def get_liveness() -> dict[str, str]:
    """Confirm that the API process is running."""

    return {
        "status": "ok",
        "service": "theervu-api",
        "check": "liveness",
    }


@health_router.get("/health/ready")
async def get_readiness() -> dict[str, str]:
    """Confirm that the API application is ready to receive requests."""

    # Dependency checks will be added when database and other
    # infrastructure connections are implemented.
    return {
        "status": "ok",
        "service": "theervu-api",
        "check": "readiness",
    }
