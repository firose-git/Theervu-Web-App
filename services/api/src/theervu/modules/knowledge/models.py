"""Database models for authorities, verified sources, chunks, and versioned rules."""

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from theervu.core.database_model_base import DatabaseModelBase
from theervu.core.database_model_mixins import TimestampMixin


class AuthorityDirectoryEntry(TimestampMixin, DatabaseModelBase):
    """An authority and its jurisdiction-specific contact channel."""

    __tablename__ = "knowledge_authority_directory"
    __table_args__ = (
        Index(
            "ix_knowledge_authority_directory_jurisdiction",
            "jurisdiction_code",
        ),
    )

    authority_directory_entry_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    jurisdiction_code: Mapped[str] = mapped_column(String(32), nullable=False)
    authority_name: Mapped[str] = mapped_column(String(250), nullable=False)
    authority_channel: Mapped[str] = mapped_column(String(100), nullable=False)
    official_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    status: Mapped[str] = mapped_column(String(40), nullable=False)


class KnowledgeSource(TimestampMixin, DatabaseModelBase):
    """A versioned source with ownership and review provenance."""

    __tablename__ = "knowledge_sources"
    __table_args__ = (
        UniqueConstraint(
            "source_url",
            "version_label",
            name="uq_knowledge_sources_source_url_version_label",
        ),
        CheckConstraint(
            "review_by_date IS NULL OR last_checked_at IS NULL "
            "OR review_by_date >= CAST(last_checked_at AS DATE)",
            name="review_date_not_before_last_check",
        ),
        Index("ix_knowledge_sources_jurisdiction_status", "jurisdiction_code", "status"),
    )

    knowledge_source_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    jurisdiction_code: Mapped[str] = mapped_column(String(32), nullable=False)
    source_title: Mapped[str] = mapped_column(String(500), nullable=False)
    source_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    publisher_name: Mapped[str] = mapped_column(String(250), nullable=False)
    owner_reference: Mapped[str] = mapped_column(String(150), nullable=False)
    reviewer_reference: Mapped[str | None] = mapped_column(String(150), nullable=True)
    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    review_by_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    version_label: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False)


class KnowledgeSourceVersion(TimestampMixin, DatabaseModelBase):
    """Store immutable content snapshots and locale metadata per source version."""

    __tablename__ = "knowledge_source_versions"
    __table_args__ = (Index("ix_knowledge_source_versions_source_id", "knowledge_source_id"),)

    knowledge_source_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    knowledge_source_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("knowledge_sources.knowledge_source_id"),
        nullable=False,
    )
    version_label: Mapped[str] = mapped_column(String(100), nullable=False)
    locale: Mapped[str] = mapped_column(String(10), nullable=False)
    content_body: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False)


class KnowledgeChunk(TimestampMixin, DatabaseModelBase):
    """Chunked, retrievable passages linked to verified knowledge sources."""

    __tablename__ = "knowledge_chunks"
    __table_args__ = (Index("ix_knowledge_chunks_source_locale", "knowledge_source_id", "locale"),)

    knowledge_chunk_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    knowledge_source_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("knowledge_sources.knowledge_source_id"),
        nullable=False,
    )
    category_code: Mapped[str] = mapped_column(String(100), nullable=False)
    jurisdiction_code: Mapped[str] = mapped_column(String(32), nullable=False)
    locale: Mapped[str] = mapped_column(String(10), nullable=False)
    excerpt_text: Mapped[str] = mapped_column(Text, nullable=False)
    keywords_text: Mapped[str] = mapped_column(String(500), nullable=False, default="")


class KnowledgeSourceReview(TimestampMixin, DatabaseModelBase):
    """Audit editorial and reviewer approval actions for knowledge sources."""

    __tablename__ = "knowledge_source_reviews"

    knowledge_source_review_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    knowledge_source_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("knowledge_sources.knowledge_source_id"),
        nullable=False,
    )
    reviewer_actor: Mapped[str] = mapped_column(String(150), nullable=False)
    decision: Mapped[str] = mapped_column(String(40), nullable=False)
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class KnowledgeRule(TimestampMixin, DatabaseModelBase):
    """A deterministic, jurisdiction-specific rule version."""

    __tablename__ = "knowledge_rules"
    __table_args__ = (
        UniqueConstraint(
            "rule_key",
            "jurisdiction_code",
            "version_number",
            name="uq_knowledge_rules_key_jurisdiction_version",
        ),
        CheckConstraint("version_number >= 1", name="version_number_positive"),
        CheckConstraint(
            "effective_until IS NULL OR effective_until >= effective_from",
            name="effective_period_valid",
        ),
        Index(
            "ix_knowledge_rules_category_status",
            "issue_category_id",
            "status",
        ),
    )

    knowledge_rule_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    issue_category_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("classification_issue_categories.issue_category_id"),
        nullable=False,
    )
    rule_key: Mapped[str] = mapped_column(String(150), nullable=False)
    jurisdiction_code: Mapped[str] = mapped_column(String(32), nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_until: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(40), nullable=False)
    rule_definition: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)


class KnowledgeRuleSource(TimestampMixin, DatabaseModelBase):
    """Associates a rule version with a supporting knowledge source."""

    __tablename__ = "knowledge_rule_sources"
    __table_args__ = (
        UniqueConstraint(
            "knowledge_rule_id",
            "knowledge_source_id",
            name="uq_knowledge_rule_sources_rule_source",
        ),
        Index("ix_knowledge_rule_sources_source", "knowledge_source_id"),
    )

    knowledge_rule_source_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    knowledge_rule_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("knowledge_rules.knowledge_rule_id"),
        nullable=False,
    )
    knowledge_source_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("knowledge_sources.knowledge_source_id"),
        nullable=False,
    )
