"""Database models for THEERVU user, guest, role, session, and recovery identities."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Index, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from theervu.core.database_model_base import DatabaseModelBase
from theervu.core.database_model_mixins import TimestampMixin


class IdentityUser(TimestampMixin, DatabaseModelBase):
    """Represent a registered THEERVU user."""

    __tablename__ = "identity_users"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    auth_subject: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True,
    )

    preferred_locale: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )


class IdentityGuestSession(DatabaseModelBase):
    """Represent a temporary guest identity without storing its raw token."""

    __tablename__ = "identity_guest_sessions"

    guest_session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    token_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True,
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


class IdentityUserProfile(TimestampMixin, DatabaseModelBase):
    """Store account credentials and profile preferences for a registered user."""

    __tablename__ = "identity_user_profiles"

    user_profile_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("identity_users.user_id"),
        nullable=False,
        unique=True,
    )
    email: Mapped[str] = mapped_column(String(254), nullable=False, unique=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notification_preferences: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )


class IdentityRole(TimestampMixin, DatabaseModelBase):
    """Define an access control role (user, super_admin, content_manager, etc.)."""

    __tablename__ = "identity_roles"

    role_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    role_code: Mapped[str] = mapped_column(String(60), nullable=False, unique=True)
    role_name: Mapped[str] = mapped_column(String(120), nullable=False)


class IdentityPermission(TimestampMixin, DatabaseModelBase):
    """Define a granular server-side permission code."""

    __tablename__ = "identity_permissions"

    permission_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    permission_code: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    description: Mapped[str] = mapped_column(String(250), nullable=False)


class IdentityRolePermission(DatabaseModelBase):
    """Associate roles with granular permissions."""

    __tablename__ = "identity_role_permissions"
    __table_args__ = (Index("ix_identity_role_permissions_role_id", "role_id"),)

    role_permission_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    role_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("identity_roles.role_id"),
        nullable=False,
    )
    permission_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("identity_permissions.permission_id"),
        nullable=False,
    )


class IdentityUserRole(TimestampMixin, DatabaseModelBase):
    """Assign a role to a registered user."""

    __tablename__ = "identity_user_roles"
    __table_args__ = (Index("ix_identity_user_roles_user_id", "user_id"),)

    user_role_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("identity_users.user_id"),
        nullable=False,
    )
    role_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("identity_roles.role_id"),
        nullable=False,
    )


class IdentityAuthenticationSession(TimestampMixin, DatabaseModelBase):
    """Track active authentication session metadata without raw token storage."""

    __tablename__ = "identity_authentication_sessions"
    __table_args__ = (Index("ix_identity_auth_sessions_user_id", "user_id"),)

    authentication_session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("identity_users.user_id"),
        nullable=True,
    )
    token_hash: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    role_code: Mapped[str] = mapped_column(String(60), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class IdentityPasswordResetToken(DatabaseModelBase):
    """Track short-lived hashed password-recovery tokens."""

    __tablename__ = "identity_password_reset_tokens"
    __table_args__ = (Index("ix_identity_password_reset_tokens_user_id", "user_id"),)

    password_reset_token_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("identity_users.user_id"),
        nullable=False,
    )
    token_hash: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
