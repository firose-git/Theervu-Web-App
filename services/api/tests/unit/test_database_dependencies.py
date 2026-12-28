"""Tests for THEERVU API database dependencies."""

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession


class FakeAsyncSessionContext:
    """Provide a lightweight asynchronous session context for tests."""

    def __init__(self, session: object) -> None:
        self.session = session
        self.closed = False

    async def __aenter__(self) -> object:
        return self.session

    async def __aexit__(
        self,
        exc_type: object,
        exc_value: object,
        traceback: object,
    ) -> None:
        self.closed = True


class FakeSessionFactory:
    """Create fake asynchronous session contexts."""

    def __init__(self, session: object) -> None:
        self.session = session
        self.context: FakeAsyncSessionContext | None = None

    def __call__(self) -> FakeAsyncSessionContext:
        self.context = FakeAsyncSessionContext(self.session)
        return self.context


def create_test_application() -> FastAPI:
    """Create an application with an endpoint using the database dependency."""

    from theervu.api.dependencies.database_dependencies import (
        get_database_session,
    )

    test_application = FastAPI()

    @test_application.get("/test/database-session")
    async def database_session_endpoint(
        database_session: AsyncSession = Depends(get_database_session),  # noqa: B008
    ) -> dict[str, bool]:
        return {"session_available": database_session is not None}

    return test_application


def test_database_dependency_returns_503_when_unconfigured() -> None:
    """Verify that database-dependent requests fail safely without a factory."""

    test_application = create_test_application()

    with TestClient(test_application) as client:
        response = client.get("/test/database-session")

    assert response.status_code == 503
    assert "Database service is not configured." in str(response.json())


def test_database_dependency_provides_and_closes_session() -> None:
    """Verify that a session is provided and its context is closed."""

    test_application = create_test_application()
    fake_session = object()
    session_factory = FakeSessionFactory(fake_session)

    test_application.state.database_session_factory = session_factory

    with TestClient(test_application) as client:
        response = client.get("/test/database-session")

    assert response.status_code == 200
    assert response.json() == {"session_available": True}
    assert session_factory.context is not None
    assert session_factory.context.closed is True
