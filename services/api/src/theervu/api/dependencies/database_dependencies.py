"""Database dependencies for THEERVU API routes."""

from collections.abc import AsyncIterator

from fastapi import HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession


async def get_database_session(
    request: Request,
) -> AsyncIterator[AsyncSession]:
    """Provide an asynchronous database session for an API request.

    The session is always closed after the request. Transaction commits
    remain the responsibility of the service layer.
    """

    session_factory = getattr(
        request.app.state,
        "database_session_factory",
        None,
    )

    if session_factory is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is not configured.",
        )

    async with session_factory() as database_session:
        yield database_session
