"""Authentication, RBAC, repository, and private storage dependencies."""

from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends, HTTPException, Request

from theervu.core.app_config import application_settings
from theervu.core.local_repository import LocalRelationalRepository
from theervu.core.security import (
    ADMIN_ROLES,
    SessionClaims,
    SlidingWindowRateLimiter,
    has_permission,
    verify_signed_token,
)
from theervu.modules.evidence.storage_adapter import LocalPrivateStorageAdapter

auth_rate_limiter = SlidingWindowRateLimiter(max_requests=60, window_seconds=60)
chat_rate_limiter = SlidingWindowRateLimiter(max_requests=40, window_seconds=60)


def get_repository(request: Request) -> LocalRelationalRepository:
    """Return the configured relational repository for API handlers."""

    repo = getattr(request.app.state, "repository", None)
    if repo is None:
        repo = LocalRelationalRepository(application_settings.local_database_path)
        request.app.state.repository = repo
    return repo  # type: ignore[no-any-return]


def get_storage(request: Request) -> LocalPrivateStorageAdapter:
    """Return the private evidence storage adapter."""

    storage = getattr(request.app.state, "storage", None)
    if storage is None:
        storage = LocalPrivateStorageAdapter(application_settings.evidence_storage_dir)
        request.app.state.storage = storage
    return storage  # type: ignore[no-any-return]


def _extract_token(request: Request, cookie_name: str) -> str | None:
    auth_header = request.headers.get("authorization", "")
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        if token:
            return token
    return request.cookies.get(cookie_name)


def get_optional_user_claims(request: Request) -> SessionClaims | None:
    """Return authenticated user or guest claims when present, else None."""

    token = _extract_token(request, "theervu_user_session")
    claims = verify_signed_token(token)
    if claims is None or claims.role not in {"user", "guest"}:
        return None
    return claims


def get_current_user_claims(request: Request) -> SessionClaims:
    """Require an authenticated registered user session."""

    token = _extract_token(request, "theervu_user_session")
    claims = verify_signed_token(token)
    if claims is None or claims.role != "user":
        raise HTTPException(
            status_code=401,
            detail={"code": "UNAUTHENTICATED", "message": "Please sign in first."},
        )
    return claims


def get_current_actor_claims(request: Request) -> SessionClaims:
    """Require either a registered user or active guest session."""

    claims = get_optional_user_claims(request)
    if claims is None:
        raise HTTPException(
            status_code=401,
            detail={"code": "UNAUTHENTICATED", "message": "User or guest session required."},
        )
    return claims


def get_current_admin_claims(request: Request) -> SessionClaims:
    """Require an authenticated staff/admin session."""

    token = _extract_token(request, "theervu_admin_session")
    claims = verify_signed_token(token)
    if claims is None or claims.role not in ADMIN_ROLES:
        raise HTTPException(
            status_code=401,
            detail={"code": "ADMIN_UNAUTHENTICATED", "message": "Admin authentication required."},
        )
    return claims


def require_admin_permission(permission: str) -> Callable[[SessionClaims], SessionClaims]:
    """Dependency factory enforcing server-side RBAC permissions."""

    def dependency(
        claims: SessionClaims = Depends(get_current_admin_claims),  # noqa: B008
    ) -> SessionClaims:
        if not has_permission(claims.role, permission):
            raise HTTPException(
                status_code=403,
                detail={
                    "code": "FORBIDDEN",
                    "message": "Your staff role does not permit this action.",
                },
            )
        return claims

    return dependency
