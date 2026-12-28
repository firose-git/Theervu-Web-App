"""User-scoped notifications API routes."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from theervu.api.dependencies.auth_dependencies import (
    get_current_user_claims,
    get_repository,
)
from theervu.core.local_repository import LocalRelationalRepository
from theervu.core.security import SessionClaims
from theervu.modules.operations.notifications_repository import (
    list_user_notifications,
    mark_user_notifications_read,
)

notifications_router = APIRouter(prefix="/notifications", tags=["Notifications"])


class NotificationPatchRequest(BaseModel):
    id: str | None = None
    mark_all: bool = False


@notifications_router.get("")
async def list_notifications(
    request: Request,
    claims: SessionClaims = Depends(get_current_user_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """List genuine event notifications belonging to the signed-in user."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        try:
            user_uuid = uuid.UUID(claims.subject_id)
        except ValueError:
            return {"notifications": [], "unread_count": 0}
        async with session_factory() as db_session:
            items = await list_user_notifications(db_session, user_id=user_uuid)
        return {
            "notifications": items,
            "unread_count": sum(1 for item in items if not item["read"]),
        }

    rows = repo.execute_query(
        "SELECT * FROM notifications WHERE user_id = ? ORDER BY created_at DESC LIMIT 100",
        (claims.subject_id,),
    )
    items = [
        {
            "id": r["notification_id"],
            "kind": r["kind"],
            "title": r["title"],
            "message": r["message"],
            "href": r["href"],
            "read": bool(r["is_read"]),
            "created_at": r["created_at"],
        }
        for r in rows
    ]
    return {
        "notifications": items,
        "unread_count": sum(1 for item in items if not item["read"]),
    }


@notifications_router.patch("")
async def mark_notifications_read(
    payload: NotificationPatchRequest,
    request: Request,
    claims: SessionClaims = Depends(get_current_user_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Mark one or all notifications as read for the authenticated user."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        try:
            user_uuid = uuid.UUID(claims.subject_id)
        except ValueError:
            return {"ok": True, "marked": 0}
        notif_uuid: uuid.UUID | None = None
        if payload.id:
            try:
                notif_uuid = uuid.UUID(payload.id)
            except ValueError:
                return {"ok": True, "marked": 0}
        async with session_factory() as db_session:
            count = await mark_user_notifications_read(
                db_session,
                user_id=user_uuid,
                notification_id=notif_uuid,
                mark_all=payload.mark_all,
            )
        return {"ok": True, "marked": count}

    if payload.mark_all:
        count = repo.execute_write(
            "UPDATE notifications SET is_read = 1 WHERE user_id = ? AND is_read = 0",
            (claims.subject_id,),
        )
    elif payload.id:
        count = repo.execute_write(
            "UPDATE notifications SET is_read = 1 WHERE notification_id = ? AND user_id = ?",
            (payload.id, claims.subject_id),
        )
    else:
        count = 0
    return {"ok": True, "marked": count}
