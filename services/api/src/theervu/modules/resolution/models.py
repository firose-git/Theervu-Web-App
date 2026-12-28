"""Database models for deterministic resolution plans, rule executions, and complaint drafts."""

import uuid
from typing import Any

from sqlalchemy import JSON, ForeignKey, Index, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from theervu.core.database_model_base import DatabaseModelBase
from theervu.core.database_model_mixins import TimestampMixin


class ResolutionActionPlan(TimestampMixin, DatabaseModelBase):
    """Store generated action plans grounded in confirmed facts and verified rules."""

    __tablename__ = "resolution_action_plans"
    __table_args__ = (Index("ix_resolution_action_plans_case_id", "case_id"),)

    resolution_action_plan_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    case_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("case_records.case_id"),
        nullable=False,
    )
    summary_text: Mapped[str] = mapped_column(Text, nullable=False)
    likely_route: Mapped[str] = mapped_column(String(250), nullable=False)
    official_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    missing_information: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    evidence_checklist: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    next_steps: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    limitations_note: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False)


class ResolutionRuleExecution(TimestampMixin, DatabaseModelBase):
    """Audit deterministic rule evaluations against confirmed case facts."""

    __tablename__ = "resolution_rule_executions"
    __table_args__ = (Index("ix_resolution_rule_executions_case_id", "case_id"),)

    resolution_rule_execution_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    case_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("case_records.case_id"),
        nullable=False,
    )
    knowledge_rule_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("knowledge_rules.knowledge_rule_id"),
        nullable=True,
    )
    rule_key: Mapped[str] = mapped_column(String(150), nullable=False)
    rule_version: Mapped[int] = mapped_column(Integer, nullable=False)
    matched: Mapped[bool] = mapped_column(nullable=False)
    evaluation_output: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)


class ComplaintDraft(TimestampMixin, DatabaseModelBase):
    """Editable complaint or request draft prepared for user review."""

    __tablename__ = "resolution_complaint_drafts"
    __table_args__ = (Index("ix_resolution_complaint_drafts_case_id", "case_id"),)

    complaint_draft_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    case_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("case_records.case_id"),
        nullable=False,
    )
    locale: Mapped[str] = mapped_column(String(10), nullable=False, default="en")
    recipient_label: Mapped[str] = mapped_column(String(250), nullable=False)
    subject_line: Mapped[str] = mapped_column(String(300), nullable=False)
    body_text: Mapped[str] = mapped_column(Text, nullable=False)
    current_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="draft")


class ComplaintDraftVersion(TimestampMixin, DatabaseModelBase):
    """Immutable edit history for a complaint draft."""

    __tablename__ = "resolution_complaint_draft_versions"
    __table_args__ = (Index("ix_resolution_draft_versions_draft_id", "complaint_draft_id"),)

    complaint_draft_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    complaint_draft_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("resolution_complaint_drafts.complaint_draft_id"),
        nullable=False,
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    subject_line: Mapped[str] = mapped_column(String(300), nullable=False)
    body_text: Mapped[str] = mapped_column(Text, nullable=False)
