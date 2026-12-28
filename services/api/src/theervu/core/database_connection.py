"""Asynchronous PostgreSQL connection management for THEERVU."""

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from theervu.core.app_config import ApplicationSettings, application_settings


def create_database_engine(
    settings: ApplicationSettings = application_settings,
) -> AsyncEngine | None:
    """Create the asynchronous database engine when configured."""

    if settings.database_url is None:
        return None

    database_url = settings.database_url.get_secret_value()

    return create_async_engine(
        database_url,
        pool_pre_ping=True,
    )


def create_database_session_factory(
    engine: AsyncEngine,
) -> async_sessionmaker[AsyncSession]:
    """Create the asynchronous database session factory."""

    return async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        autoflush=False,
        expire_on_commit=False,
    )
