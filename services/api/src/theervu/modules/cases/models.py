"""Database models for THEERVU case management, intake, and status history."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from theervu.core.database_model_base import DatabaseModelBase
from theervu.core.database_model_mixins import TimestampMixin


class CaseRecord(TimestampMixin, DatabaseModelBase):
    """Represent a user's problem-resolution case."""

    __tablename__ = "case_records"

    __table_args__ = (
        CheckConstraint(
            """
            (owner_user_id IS NOT NULL AND guest_session_id IS NULL)
            OR
            (owner_user_id IS NULL AND guest_session_id IS NOT NULL)
            """,
            name="exactly_one_owner",
        ),
        Index("ix_case_records_owner_user_id", "owner_user_id"),
        Index("ix_case_records_guest_session_id", "guest_session_id"),
        Index("ix_case_records_status", "status"),
    )

    case_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    owner_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("identity_users.user_id"),
        nullable=True,
    )

    guest_session_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("identity_guest_sessions.guest_session_id"),
        nullable=True,
    )

    locale: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    jurisdiction: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    category: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
    )


class CaseParty(TimestampMixin, DatabaseModelBase):
    """Represent a seller, provider or other party connected to a case."""

    __tablename__ = "case_parties"

    __table_args__ = (Index("ix_case_parties_case_id", "case_id"),)

    case_party_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    case_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("case_records.case_id"),
        nullable=False,
    )

    party_type: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
    )

    display_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    contact_data: Mapped[dict[str, Any] | None] = mapped_column(
        JSON,
        nullable=True,
    )


class CaseEvent(DatabaseModelBase):
    """Represent an append-only activity event for a case."""

    __tablename__ = "case_events"

    __table_args__ = (
        Index("ix_case_events_case_id", "case_id"),
        Index("ix_case_events_created_at", "created_at"),
    )

    case_event_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    case_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("case_records.case_id"),
        nullable=False,
    )

    actor: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    event_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    safe_metadata: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


class CaseIntakeDetail(TimestampMixin, DatabaseModelBase):
    """Store user-supplied problem narrative and structured intake details."""

    __tablename__ = "case_intake_details"

    case_intake_detail_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    case_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("case_records.case_id"),
        nullable=False,
        unique=True,
    )
    case_reference: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    problem_description: Mapped[str] = mapped_column(Text, nullable=False)
    incident_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    amount_decimal: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    currency_code: Mapped[str] = mapped_column(String(8), nullable=False, default="INR")
    order_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    expected_outcome: Mapped[str | None] = mapped_column(String(500), nullable=True)
    guided_answers: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)


class CaseStatusHistory(DatabaseModelBase):
    """Append-only transition log for case status updates."""

    __tablename__ = "case_status_history"
    __table_args__ = (Index("ix_case_status_history_case_id", "case_id"),)

    case_status_history_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    case_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("case_records.case_id"),
        nullable=False,
    )
    previous_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    next_status: Mapped[str] = mapped_column(String(40), nullable=False)
    changed_by_actor: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
