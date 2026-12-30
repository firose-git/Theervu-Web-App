"""Tests for THEERVU asynchronous database connection management."""

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from theervu.core.app_config import ApplicationSettings
from theervu.core.database_connection import (
    create_database_engine,
    create_database_session_factory,
)


def test_database_engine_is_not_created_without_database_url(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify that no engine is created when the database URL is absent."""

    monkeypatch.delenv("DATABASE_URL", raising=False)
    settings = ApplicationSettings(_env_file=None)

    engine = create_database_engine(settings)

    assert engine is None


@pytest.mark.asyncio
async def test_database_engine_is_created_when_configured() -> None:
    """Verify that a configured PostgreSQL URL creates an async engine."""

    database_url = "postgresql+asyncpg://test_user:test_password@localhost:5432/theervu_test"
    settings = ApplicationSettings.model_validate(
        {"DATABASE_URL": database_url},
        context=None,
    )

    engine = create_database_engine(settings)

    assert isinstance(engine, AsyncEngine)
    assert engine.url.drivername == "postgresql+asyncpg"
    assert engine.url.host == "localhost"
    assert engine.url.database == "theervu_test"

    await engine.dispose()


@pytest.mark.asyncio
async def test_database_session_factory_creates_async_sessions() -> None:
    """Verify that the session factory creates asynchronous sessions."""

    settings = ApplicationSettings.model_validate(
        {
            "DATABASE_URL": (
                "postgresql+asyncpg://test_user:test_password@localhost:5432/theervu_test"
            )
        }
    )
    engine = create_database_engine(settings)

    assert engine is not None

    try:
        session_factory = create_database_session_factory(engine)

        async with session_factory() as session:
            assert isinstance(session, AsyncSession)
            assert not session.in_transaction()
    finally:
        await engine.dispose()
