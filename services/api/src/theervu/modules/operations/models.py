"""Database models for notifications, audit logs, system settings, and user feedback."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Index, Integer, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from theervu.core.database_model_base import DatabaseModelBase
from theervu.core.database_model_mixins import TimestampMixin


class UserNotification(TimestampMixin, DatabaseModelBase):
    """Store genuine event notifications scoped to a single user."""

    __tablename__ = "operations_notifications"
    __table_args__ = (Index("ix_operations_notifications_user_id", "user_id"),)

    notification_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("identity_users.user_id"),
        nullable=False,
    )
    kind: Mapped[str] = mapped_column(String(40), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    target_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class AuditLogEntry(DatabaseModelBase):
    """Append-only security and governance audit log without sensitive payloads."""

    __tablename__ = "operations_audit_logs"
    __table_args__ = (Index("ix_operations_audit_logs_created_at", "created_at"),)

    audit_log_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    actor_type: Mapped[str] = mapped_column(String(40), nullable=False)
    actor_identifier: Mapped[str] = mapped_column(String(150), nullable=False)
    action_code: Mapped[str] = mapped_column(String(100), nullable=False)
    detail_summary: Mapped[str] = mapped_column(String(500), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class SystemSetting(TimestampMixin, DatabaseModelBase):
    """Store controlled platform configuration settings."""

    __tablename__ = "operations_system_settings"

    system_setting_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    setting_key: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    setting_value: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)


class UserFeedback(TimestampMixin, DatabaseModelBase):
    """Store moderated user feedback and case helpfulness signals."""

    __tablename__ = "operations_user_feedback"

    user_feedback_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    case_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("case_records.case_id"),
        nullable=True,
    )
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    context_label: Mapped[str] = mapped_column(String(120), nullable=False)
    quote_text: Mapped[str] = mapped_column(Text, nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    moderation_status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending")
