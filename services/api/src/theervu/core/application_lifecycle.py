"""Application startup and shutdown lifecycle for THEERVU API."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

lifecycle_logger = logging.getLogger("theervu.api.lifecycle")


@asynccontextmanager
async def application_lifespan(
    application: FastAPI,
) -> AsyncIterator[None]:
    """Manage application startup and graceful shutdown."""

    lifecycle_logger.info("Application startup initiated")

    try:
        yield
    finally:
        lifecycle_logger.info("Application shutdown initiated")
