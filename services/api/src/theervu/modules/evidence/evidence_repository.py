"""Async PostgreSQL repository for private evidence files, extraction jobs, and facts."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from theervu.core.security import SessionClaims
from theervu.modules.cases.models import CaseRecord
from theervu.modules.evidence.models import (
    EvidenceFile,
    EvidenceProcessingJob,
    ExtractedFact,
)


def format_pg_doc(doc: EvidenceFile) -> dict[str, Any]:
    """Map EvidenceFile row to existing /api/v1/documents response contract."""

    return {
        "id": str(doc.evidence_file_id),
        "case_id": str(doc.case_id),
        "original_name": doc.original_filename or "",
        "media_type": doc.media_type,
        "size_bytes": doc.file_size_bytes,
        "checksum_sha256": doc.checksum_sha256,
        "status": doc.status,
        "uploaded_at": doc.created_at.isoformat(),
    }


def format_pg_fact(fact: ExtractedFact) -> dict[str, Any]:
    """Map ExtractedFact row to existing /api/v1/cases/{id}/facts contract."""

    return {
        "fact_id": str(fact.extracted_fact_id),
        "case_id": str(fact.case_id),
        "evidence_file_id": str(fact.evidence_file_id) if fact.evidence_file_id else None,
        "fact_type": fact.fact_type,
        "candidate_value": fact.candidate_value,
        "confirmed_value": fact.confirmed_value,
        "status": fact.status,
        "source_page_number": fact.source_page_number,
        "source_region": fact.source_region,
        "confirmed_at": fact.confirmed_at.isoformat() if fact.confirmed_at else None,
        "created_at": fact.created_at.isoformat(),
        "updated_at": fact.updated_at.isoformat(),
    }


async def list_pg_documents(
    session: AsyncSession,
    *,
    claims: SessionClaims,
    case_uuid: uuid.UUID | None = None,
) -> list[dict[str, Any]]:
    """List non-deleted documents strictly owned by the authenticated actor."""

    try:
        actor_uuid = uuid.UUID(claims.subject_id)
    except ValueError:
        return []

    owner_filter = (
        CaseRecord.owner_user_id == actor_uuid
        if claims.role == "user"
        else CaseRecord.guest_session_id == actor_uuid
    )
    stmt = (
        select(EvidenceFile)
        .join(CaseRecord, EvidenceFile.case_id == CaseRecord.case_id)
        .where(owner_filter, EvidenceFile.deleted_at.is_(None))
        .order_by(EvidenceFile.created_at.desc())
    )
    if case_uuid is not None:
        stmt = stmt.where(EvidenceFile.case_id == case_uuid)
    rows = (await session.execute(stmt)).scalars().all()
    return [format_pg_doc(doc) for doc in rows]


async def get_owned_pg_document(
    session: AsyncSession,
    *,
    doc_id: str,
    claims: SessionClaims,
) -> EvidenceFile | None:
    """Fetch a non-deleted document only if its parent case belongs to the actor."""

    try:
        doc_uuid = uuid.UUID(doc_id)
        actor_uuid = uuid.UUID(claims.subject_id)
    except ValueError:
        return None

    owner_filter = (
        CaseRecord.owner_user_id == actor_uuid
        if claims.role == "user"
        else CaseRecord.guest_session_id == actor_uuid
    )
    stmt = (
        select(EvidenceFile)
        .join(CaseRecord, EvidenceFile.case_id == CaseRecord.case_id)
        .where(
            EvidenceFile.evidence_file_id == doc_uuid,
            EvidenceFile.deleted_at.is_(None),
            owner_filter,
        )
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def create_pg_evidence_with_job(
    session: AsyncSession,
    *,
    case_id: uuid.UUID,
    object_key: str,
    original_filename: str,
    media_type: str,
    file_size_bytes: int,
    checksum_sha256: str,
    extraction_status: str,
    extractor_name: str,
    safe_failure_code: str | None,
    candidates: list[Any],
) -> EvidenceFile:
    """Persist EvidenceFile, EvidenceProcessingJob, and unconfirmed candidate facts."""

    now = datetime.now(UTC)
    doc_uuid = uuid.uuid4()
    doc = EvidenceFile(
        evidence_file_id=doc_uuid,
        case_id=case_id,
        object_key=object_key,
        original_filename=original_filename,
        media_type=media_type,
        file_size_bytes=file_size_bytes,
        checksum_sha256=checksum_sha256,
        status="validated",
        validated_at=now,
    )
    session.add(doc)
    await session.flush()

    session.add(
        EvidenceProcessingJob(
            evidence_processing_job_id=uuid.uuid4(),
            case_id=case_id,
            evidence_file_id=doc_uuid,
            idempotency_key=f"extract:{doc_uuid}",
            status=extraction_status,
            attempt_count=1,
            extractor_name=extractor_name,
            safe_failure_code=safe_failure_code,
            completed_at=now,
        )
    )

    for candidate in candidates:
        session.add(
            ExtractedFact(
                extracted_fact_id=uuid.uuid4(),
                case_id=case_id,
                evidence_file_id=doc_uuid,
                fact_type=candidate.fact_type,
                candidate_value=candidate.candidate_value,
                confirmed_value=None,
                status="candidate",
                source_page_number=candidate.source_page_number,
                source_region={"confidence": candidate.confidence},
                confirmed_at=None,
            )
        )

    await session.commit()
    await session.refresh(doc)
    return doc


async def list_pg_case_jobs(session: AsyncSession, case_id: uuid.UUID) -> list[dict[str, Any]]:
    """Return safe extraction job statuses for an owned case."""

    stmt = (
        select(EvidenceProcessingJob, EvidenceFile)
        .join(
            EvidenceFile,
            EvidenceProcessingJob.evidence_file_id == EvidenceFile.evidence_file_id,
        )
        .where(EvidenceProcessingJob.case_id == case_id)
        .order_by(EvidenceProcessingJob.created_at.desc())
    )
    rows = (await session.execute(stmt)).all()
    return [
        {
            "job_id": str(job.evidence_processing_job_id),
            "case_id": str(job.case_id),
            "evidence_file_id": str(job.evidence_file_id),
            "status": job.status,
            "attempt_count": job.attempt_count,
            "extractor_name": job.extractor_name,
            "safe_failure_code": job.safe_failure_code,
            "original_filename": doc.original_filename or "",
            "media_type": doc.media_type,
            "created_at": job.created_at.isoformat(),
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
        }
        for job, doc in rows
    ]


async def list_pg_case_facts(session: AsyncSession, case_id: uuid.UUID) -> list[dict[str, Any]]:
    """Return candidate and confirmed facts for an owned case."""

    stmt = (
        select(ExtractedFact)
        .where(ExtractedFact.case_id == case_id)
        .order_by(ExtractedFact.created_at.desc())
    )
    rows = (await session.execute(stmt)).scalars().all()
    return [format_pg_fact(fact) for fact in rows]


async def get_confirmed_pg_facts_map(
    session: AsyncSession, case_id: uuid.UUID
) -> dict[str, str]:
    """Return a mapping of fact_type -> confirmed_value for confirmed facts only."""

    stmt = select(ExtractedFact.fact_type, ExtractedFact.confirmed_value).where(
        ExtractedFact.case_id == case_id,
        ExtractedFact.status == "confirmed",
        ExtractedFact.confirmed_value.is_not(None),
    )
    rows = (await session.execute(stmt)).all()
    return {str(ftype): str(fval) for ftype, fval in rows if fval is not None}
