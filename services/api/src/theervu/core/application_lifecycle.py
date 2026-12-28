"""Application startup and shutdown lifecycle for THEERVU API."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from theervu.core.database_connection import (
    create_database_engine,
    create_database_session_factory,
)

lifecycle_logger = logging.getLogger("theervu.api.lifecycle")


@asynccontextmanager
async def application_lifespan(
    application: FastAPI,
) -> AsyncIterator[None]:
    """Manage application startup and graceful shutdown."""

    lifecycle_logger.info("Application startup initiated")

    database_engine = create_database_engine()

    application.state.database_engine = database_engine
    application.state.database_session_factory = (
        create_database_session_factory(database_engine) if database_engine is not None else None
    )

    try:
        yield
    finally:
        lifecycle_logger.info("Application shutdown initiated")

        if database_engine is not None:
            await database_engine.dispose()
