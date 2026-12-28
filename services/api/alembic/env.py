"""Alembic migration environment for THEERVU API."""

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

import theervu.core.database_model_registry  # noqa: F401
from theervu.core.app_config import application_settings
from theervu.core.database_model_base import DatabaseModelBase

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = DatabaseModelBase.metadata


def get_database_url() -> str:
    """Return the configured database URL without exposing credentials."""

    database_url = application_settings.database_url

    if database_url is None:
        raise RuntimeError("DATABASE_URL must be configured before running Alembic migrations.")

    return database_url.get_secret_value()


def run_migrations_offline() -> None:
    """Run migrations in offline SQL-generation mode."""

    context.configure(
        url=get_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """Configure Alembic using an active database connection."""

    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Run migrations through an asynchronous SQLAlchemy engine."""

    connectable = create_async_engine(
        get_database_url(),
        poolclass=pool.NullPool,
    )

    try:
        async with connectable.connect() as connection:
            await connection.run_sync(do_run_migrations)
    finally:
        await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations using an asynchronous database connection."""

    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
