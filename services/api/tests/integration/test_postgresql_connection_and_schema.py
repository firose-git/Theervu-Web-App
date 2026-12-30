"""PostgreSQL integration tests against the configured development database."""

from __future__ import annotations

import os

import pytest
from sqlalchemy import text

from theervu.core.app_config import application_settings
from theervu.core.database_connection import (
    create_database_engine,
    create_database_session_factory,
)


@pytest.mark.asyncio
async def test_postgresql_dev_database_connected_and_migrated() -> None:
    """Verify live PostgreSQL connectivity, target database, and 37 migrated domain tables."""

    if application_settings.database_url is None:
        pytest.skip("DATABASE_URL is not configured.")

    engine = create_database_engine()
    assert engine is not None
    session_factory = create_database_session_factory(engine)

    try:
        async with session_factory() as session:
            db_name = (await session.execute(text("SELECT current_database()"))).scalar_one()
            expected_db = os.getenv("EXPECTED_TEST_DATABASE", "theervu_dev")
            assert db_name == expected_db

            rev = (
                await session.execute(text("SELECT version_num FROM alembic_version"))
            ).scalar_one()
            assert rev == "0002_nullable_session_user"

            table_count = (
                await session.execute(
                    text(
                        "SELECT COUNT(*) FROM information_schema.tables "
                        "WHERE table_schema = 'public' AND table_name != 'alembic_version'"
                    )
                )
            ).scalar_one()
            assert table_count == 37
    finally:
        await engine.dispose()
