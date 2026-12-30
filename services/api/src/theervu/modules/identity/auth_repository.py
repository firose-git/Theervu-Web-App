"""Async PostgreSQL repository for user identity, sessions, and recovery."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from theervu.modules.cases.models import CaseRecord
from theervu.modules.identity.models import (
    IdentityAuthenticationSession,
    IdentityGuestSession,
    IdentityPasswordResetToken,
    IdentityUser,
    IdentityUserProfile,
)
from theervu.modules.operations.models import AuditLogEntry
from theervu.modules.operations.notifications_repository import create_user_notification


def sanitize_pg_user(
    user: IdentityUser,
    profile: IdentityUserProfile,
    case_count: int = 0,
) -> dict[str, Any]:
    """Format normalized IdentityUser + IdentityUserProfile into the API contract."""

    return {
        "id": str(user.user_id),
        "full_name": profile.full_name,
        "email": profile.email,
        "preferred_locale": user.preferred_locale,
        "role": "user",
        "case_count": case_count,
        "notification_preferences": dict(profile.notification_preferences or {}),
        "deletion_requested_at": None,
        "created_at": user.created_at.isoformat(),
        "updated_at": profile.updated_at.isoformat(),
    }


async def record_pg_audit(
    session: AsyncSession,
    *,
    actor_type: str,
    actor_identifier: str,
    action_code: str,
    detail_summary: str,
) -> None:
    """Append an audit log entry without sensitive payloads."""

    session.add(
        AuditLogEntry(
            audit_log_id=uuid.uuid4(),
            actor_type=actor_type,
            actor_identifier=actor_identifier,
            action_code=action_code,
            detail_summary=detail_summary[:500],
        )
    )
    await session.flush()


async def get_user_by_email(
    session: AsyncSession, email: str
) -> tuple[IdentityUser, IdentityUserProfile] | None:
    """Fetch user and profile by normalized email."""

    stmt = (
        select(IdentityUser, IdentityUserProfile)
        .join(IdentityUserProfile, IdentityUser.user_id == IdentityUserProfile.user_id)
        .where(IdentityUserProfile.email == email)
    )
    row = (await session.execute(stmt)).first()
    if row is None:
        return None
    return row[0], row[1]


async def get_user_by_id(
    session: AsyncSession, user_id: uuid.UUID
) -> tuple[IdentityUser, IdentityUserProfile] | None:
    """Fetch user and profile by UUID."""

    stmt = (
        select(IdentityUser, IdentityUserProfile)
        .join(IdentityUserProfile, IdentityUser.user_id == IdentityUserProfile.user_id)
        .where(IdentityUser.user_id == user_id)
    )
    row = (await session.execute(stmt)).first()
    if row is None:
        return None
    return row[0], row[1]


async def count_user_cases(session: AsyncSession, user_id: uuid.UUID) -> int:
    """Count cases owned by a registered user."""

    stmt = select(func.count()).select_from(CaseRecord).where(CaseRecord.owner_user_id == user_id)
    return int((await session.execute(stmt)).scalar_one() or 0)


async def register_pg_user(
    session: AsyncSession,
    *,
    email: str,
    full_name: str,
    password_hash: str,
    preferred_locale: str,
) -> tuple[IdentityUser, IdentityUserProfile]:
    """Create IdentityUser, IdentityUserProfile, welcome notification, and audit entry."""

    user_id = uuid.uuid4()
    user = IdentityUser(
        user_id=user_id,
        auth_subject=f"local:{user_id}",
        preferred_locale=preferred_locale,
    )
    profile = IdentityUserProfile(
        user_profile_id=uuid.uuid4(),
        user_id=user_id,
        email=email,
        full_name=full_name,
        password_hash=password_hash,
        is_active=True,
        notification_preferences={"case_updates": True, "security_alerts": True},
    )
    session.add(user)
    session.add(profile)
    await session.flush()

    await record_pg_audit(
        session,
        actor_type="user",
        actor_identifier=email,
        action_code="USER_REGISTERED",
        detail_summary=f"Registered account {user_id}",
    )
    await create_user_notification(
        session,
        user_id=user_id,
        kind="security",
        title="Welcome to THEERVU",
        message="Your private workspace is ready.",
        href="/app/problem/start",
    )
    await session.commit()
    await session.refresh(user)
    await session.refresh(profile)
    return user, profile


async def create_pg_auth_session(
    session: AsyncSession,
    *,
    user_id: uuid.UUID | None,
    token_hash: str,
    role_code: str = "user",
    ttl_days: int = 7,
) -> None:
    """Persist hashed authentication session metadata."""

    session.add(
        IdentityAuthenticationSession(
            authentication_session_id=uuid.uuid4(),
            user_id=user_id,
            token_hash=token_hash,
            role_code=role_code,
            expires_at=datetime.now(UTC) + timedelta(days=ttl_days),
        )
    )
    await session.commit()


async def revoke_pg_auth_session(
    session: AsyncSession,
    *,
    token_hash: str,
) -> int:
    """Mark an active PostgreSQL authentication session as revoked."""

    result = await session.execute(
        update(IdentityAuthenticationSession)
        .where(
            IdentityAuthenticationSession.token_hash == token_hash,
            IdentityAuthenticationSession.revoked_at.is_(None),
        )
        .values(revoked_at=datetime.now(UTC))
    )
    await session.commit()
    return int(getattr(result, "rowcount", 0) or 0)


async def is_pg_auth_session_active(
    session: AsyncSession,
    *,
    token_hash: str,
    require_record: bool = False,
) -> bool:
    """Return True if the session record is unrevoked and unexpired in PostgreSQL.

    When require_record is True (used for env-super-admin tokens), a missing
    session row fails closed and returns False.
    """

    stmt = select(IdentityAuthenticationSession).where(
        IdentityAuthenticationSession.token_hash == token_hash
    )
    record = (await session.execute(stmt)).scalar_one_or_none()
    if record is None:
        return not require_record
    if record.revoked_at is not None:
        return False
    return record.expires_at > datetime.now(UTC)


async def create_pg_password_reset_token(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    token_hash: str,
    ttl_minutes: int = 30,
) -> None:
    """Persist hashed one-time password reset token."""

    session.add(
        IdentityPasswordResetToken(
            password_reset_token_id=uuid.uuid4(),
            user_id=user_id,
            token_hash=token_hash,
            expires_at=datetime.now(UTC) + timedelta(minutes=ttl_minutes),
        )
    )
    await session.commit()


async def consume_pg_password_reset_token(
    session: AsyncSession,
    *,
    token_hash: str,
    new_password_hash: str,
) -> IdentityUserProfile | None:
    """Validate and consume a one-time reset token, updating password_hash."""

    now = datetime.now(UTC)
    stmt = select(IdentityPasswordResetToken).where(
        IdentityPasswordResetToken.token_hash == token_hash
    )
    token_row = (await session.execute(stmt)).scalar_one_or_none()
    if token_row is None or token_row.used_at is not None or token_row.expires_at < now:
        return None

    token_row.used_at = now
    await session.execute(
        update(IdentityUserProfile)
        .where(IdentityUserProfile.user_id == token_row.user_id)
        .values(password_hash=new_password_hash)
    )
    await session.commit()
    res = await get_user_by_id(session, token_row.user_id)
    return res[1] if res else None


async def create_pg_guest_session(
    session: AsyncSession,
    *,
    token_hash: str,
    ttl_days: int = 7,
) -> IdentityGuestSession:
    """Create a temporary guest session."""

    guest = IdentityGuestSession(
        guest_session_id=uuid.uuid4(),
        token_hash=token_hash,
        expires_at=datetime.now(UTC) + timedelta(days=ttl_days),
    )
    session.add(guest)
    await session.commit()
    await session.refresh(guest)
    return guest
