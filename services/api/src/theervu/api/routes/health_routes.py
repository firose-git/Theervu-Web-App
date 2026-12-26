"""Health-check routes for the THEERVU API."""

from fastapi import APIRouter

health_router = APIRouter(tags=["Health"])


@health_router.get("/health")
async def get_application_health() -> dict[str, str]:
    """Report whether the API application is responding."""

    return {
        "status": "ok",
        "service": "theervu-api",
    }
