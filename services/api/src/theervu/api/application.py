"""FastAPI application entry point for THEERVU."""

from fastapi import FastAPI

from theervu.api.routes.health_routes import health_router
from theervu.core.app_config import application_settings
from theervu.core.application_lifecycle import application_lifespan
from theervu.core.exception_handlers import register_exception_handlers
from theervu.core.logging_config import configure_logging
from theervu.core.request_middleware import add_correlation_id

configure_logging()

application = FastAPI(
    title=application_settings.application_name,
    version=application_settings.application_version,
    lifespan=application_lifespan,
)

register_exception_handlers(application)
application.middleware("http")(add_correlation_id)
application.include_router(health_router)
