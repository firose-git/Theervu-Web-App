"""FastAPI application entry point for THEERVU."""

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from theervu.api.routes.admin_routes import admin_router
from theervu.api.routes.auth_routes import auth_router
from theervu.api.routes.cases_routes import cases_router
from theervu.api.routes.chatbot_routes import chatbot_router
from theervu.api.routes.evidence_routes import evidence_router
from theervu.api.routes.health_routes import health_router
from theervu.api.routes.notifications_routes import notifications_router
from theervu.api.routes.resolution_routes import resolution_router
from theervu.core.app_config import application_settings
from theervu.core.application_lifecycle import application_lifespan
from theervu.core.exception_handlers import register_exception_handlers
from theervu.core.logging_config import configure_logging
from theervu.core.request_middleware import add_correlation_id

configure_logging()

_is_production = application_settings.environment == "production"

application = FastAPI(
    title=application_settings.application_name,
    version=application_settings.application_version,
    lifespan=application_lifespan,
    docs_url=None if _is_production else "/docs",
    redoc_url=None if _is_production else "/redoc",
    openapi_url=None if _is_production else "/openapi.json",
)


async def add_security_headers(
    request: Request,
    call_next: RequestResponseEndpoint,
) -> Response:
    """Attach baseline security headers to all API responses."""

    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if application_settings.environment == "production":
        response.headers.setdefault(
            "Strict-Transport-Security",
            "max-age=31536000; includeSubDomains",
        )
    return response


allowed_origins = [
    origin.strip() for origin in application_settings.cors_origins.split(",") if origin.strip()
]

application.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Correlation-ID"],
)

register_exception_handlers(application)
application.middleware("http")(add_security_headers)
application.middleware("http")(add_correlation_id)

# Health endpoints live outside /api/v1
application.include_router(health_router)

# Versioned business API under /api/v1
api_v1_router = APIRouter(prefix=application_settings.api_prefix)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(cases_router)
api_v1_router.include_router(evidence_router)
api_v1_router.include_router(resolution_router)
api_v1_router.include_router(chatbot_router)
api_v1_router.include_router(notifications_router)
api_v1_router.include_router(admin_router)
application.include_router(api_v1_router)
