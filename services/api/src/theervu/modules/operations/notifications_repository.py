"""Async PostgreSQL repository for user-scoped notifications."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from theervu.modules.operations.models import UserNotification


async def list_user_notifications(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """Return notifications scoped strictly to the authenticated user."""

    stmt = (
        select(UserNotification)
        .where(UserNotification.user_id == user_id)
        .order_by(UserNotification.created_at.desc())
        .limit(limit)
    )
    rows = (await session.execute(stmt)).scalars().all()
    return [
        {
            "id": str(row.notification_id),
            "kind": row.kind,
            "title": row.title,
            "message": row.message,
            "href": row.target_path,
            "read": bool(row.is_read),
            "created_at": row.created_at.isoformat(),
        }
        for row in rows
    ]


async def mark_user_notifications_read(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    notification_id: uuid.UUID | None = None,
    mark_all: bool = False,
) -> int:
    """Mark one or all notifications as read for the authenticated user."""

    if mark_all:
        stmt = (
            update(UserNotification)
            .where(
                UserNotification.user_id == user_id,
                UserNotification.is_read.is_(False),
            )
            .values(is_read=True)
        )
    elif notification_id is not None:
        stmt = (
            update(UserNotification)
            .where(
                UserNotification.notification_id == notification_id,
                UserNotification.user_id == user_id,
            )
            .values(is_read=True)
        )
    else:
        return 0

    result = await session.execute(stmt)
    await session.commit()
    return int(getattr(result, "rowcount", 0) or 0)


async def create_user_notification(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    kind: str,
    title: str,
    message: str,
    href: str | None = None,
) -> UserNotification:
    """Create a genuine event notification for a user."""

    entry = UserNotification(
        notification_id=uuid.uuid4(),
        user_id=user_id,
        kind=kind,
        title=title,
        message=message,
        target_path=href,
        is_read=False,
    )
    session.add(entry)
    await session.flush()
    return entry
