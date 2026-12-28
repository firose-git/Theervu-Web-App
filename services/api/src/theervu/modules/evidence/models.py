"""Database models for evidence files, processing jobs, and extracted facts."""

import uuid
from datetime import datetime

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from theervu.core.database_model_base import DatabaseModelBase
from theervu.core.database_model_mixins import TimestampMixin


class EvidenceFile(DatabaseModelBase, TimestampMixin):
    """Store metadata for an evidence object held in private storage."""

    __tablename__ = "evidence_files"
    __table_args__ = (
        CheckConstraint(
            "file_size_bytes >= 0",
            name="file_size_non_negative",
        ),
    )

    evidence_file_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    case_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("case_records.case_id"),
        nullable=False,
        index=True,
    )
    object_key: Mapped[str] = mapped_column(
        String(512),
        nullable=False,
        unique=True,
    )
    original_filename: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    media_type: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )
    file_size_bytes: Mapped[int] = mapped_column(
        nullable=False,
    )
    checksum_sha256: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
    )
    validated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )


class ExtractedFact(DatabaseModelBase, TimestampMixin):
    """Store candidate facts separately from user-confirmed values."""

    __tablename__ = "extracted_facts"
    __table_args__ = (
        CheckConstraint(
            "source_page_number IS NULL OR source_page_number >= 1",
            name="source_page_number_positive",
        ),
    )

    extracted_fact_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    case_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("case_records.case_id"),
        nullable=False,
        index=True,
    )
    evidence_file_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("evidence_files.evidence_file_id"),
        nullable=True,
        index=True,
    )
    fact_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    candidate_value: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    confirmed_value: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
    )
    source_page_number: Mapped[int | None] = mapped_column(
        nullable=True,
    )
    source_region: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )


class EvidenceProcessingJob(DatabaseModelBase, TimestampMixin):
    """Track asynchronous extraction/OCR job execution and safe failures."""

    __tablename__ = "evidence_processing_jobs"
    __table_args__ = (CheckConstraint("attempt_count >= 0", name="attempt_count_non_negative"),)

    evidence_processing_job_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    case_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("case_records.case_id"),
        nullable=False,
        index=True,
    )
    evidence_file_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("evidence_files.evidence_file_id"),
        nullable=False,
        index=True,
    )
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(String(40), nullable=False)
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    extractor_name: Mapped[str] = mapped_column(String(80), nullable=False)
    safe_failure_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
