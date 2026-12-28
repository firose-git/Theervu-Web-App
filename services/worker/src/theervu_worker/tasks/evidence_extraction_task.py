"""Idempotent background task for evidence text/OCR extraction."""

from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select

from theervu.core.app_config import application_settings
from theervu.core.database_connection import (
    create_database_engine,
    create_database_session_factory,
)
from theervu.core.local_repository import LocalRelationalRepository, utc_now_iso
from theervu.modules.cases.models import CaseRecord
from theervu.modules.evidence.extractor import run_evidence_extraction
from theervu.modules.evidence.models import (
    EvidenceFile,
    EvidenceProcessingJob,
    ExtractedFact,
)
from theervu.modules.evidence.storage_adapter import LocalPrivateStorageAdapter
from theervu_worker.worker_application import celery_application
from theervu_worker.worker_config import worker_settings


async def process_evidence_extraction_pg(
    *,
    storage: LocalPrivateStorageAdapter,
    evidence_file_id: uuid.UUID,
) -> dict[str, Any]:
    """Execute idempotent extraction against the authoritative PostgreSQL database."""

    engine = create_database_engine()
    if engine is None:
        return {"status": "failed", "reason": "DATABASE_URL_NOT_CONFIGURED"}
    session_factory = create_database_session_factory(engine)
    try:
        async with session_factory() as session:
            doc = (
                await session.execute(
                    select(EvidenceFile).where(EvidenceFile.evidence_file_id == evidence_file_id)
                )
            ).scalar_one_or_none()
            if doc is None:
                return {"status": "skipped", "reason": "EVIDENCE_NOT_FOUND"}

            idem_key = f"extract:{evidence_file_id}"
            existing_job = (
                await session.execute(
                    select(EvidenceProcessingJob).where(
                        EvidenceProcessingJob.idempotency_key == idem_key
                    )
                )
            ).scalar_one_or_none()
            if existing_job and existing_job.status in {
                "completed",
                "ocr_required",
                "ocr_unavailable",
            }:
                return {
                    "status": existing_job.status,
                    "job_id": str(existing_job.evidence_processing_job_id),
                    "idempotent_replay": True,
                }

            content = storage.read_bytes(doc.object_key)
            if content is None:
                return {"status": "failed", "reason": "STORED_FILE_MISSING"}

            case_row = (
                await session.execute(select(CaseRecord).where(CaseRecord.case_id == doc.case_id))
            ).scalar_one_or_none()
            locale = case_row.locale if case_row else "en"
            result = run_evidence_extraction(
                content=content,
                media_type=doc.media_type,
                locale=locale,
            )
            now = datetime.now(UTC)
            if existing_job:
                existing_job.status = result.status
                existing_job.attempt_count += 1
                existing_job.extractor_name = result.extractor_name
                existing_job.safe_failure_code = result.safe_failure_code
                existing_job.completed_at = now
                job_id = str(existing_job.evidence_processing_job_id)
            else:
                job = EvidenceProcessingJob(
                    evidence_processing_job_id=uuid.uuid4(),
                    case_id=doc.case_id,
                    evidence_file_id=doc.evidence_file_id,
                    idempotency_key=idem_key,
                    status=result.status,
                    attempt_count=1,
                    extractor_name=result.extractor_name,
                    safe_failure_code=result.safe_failure_code,
                    completed_at=now,
                )
                session.add(job)
                job_id = str(job.evidence_processing_job_id)

            for cand in result.candidates:
                dup = (
                    await session.execute(
                        select(ExtractedFact).where(
                            ExtractedFact.evidence_file_id == doc.evidence_file_id,
                            ExtractedFact.fact_type == cand.fact_type,
                            ExtractedFact.candidate_value == cand.candidate_value,
                        )
                    )
                ).scalar_one_or_none()
                if dup is None:
                    session.add(
                        ExtractedFact(
                            extracted_fact_id=uuid.uuid4(),
                            case_id=doc.case_id,
                            evidence_file_id=doc.evidence_file_id,
                            fact_type=cand.fact_type,
                            candidate_value=cand.candidate_value,
                            confirmed_value=None,
                            status="candidate",
                            source_page_number=cand.source_page_number,
                            source_region={"confidence": cand.confidence},
                        )
                    )
            await session.commit()
            return {
                "status": result.status,
                "job_id": job_id,
                "candidates_found": len(result.candidates),
                "idempotent_replay": False,
            }
    finally:
        await engine.dispose()


def run_worker_extraction_sync(evidence_file_id: str) -> dict[str, Any]:
    """Run worker extraction against PostgreSQL when DATABASE_URL is configured."""

    if application_settings.database_url is not None:
        storage = LocalPrivateStorageAdapter(application_settings.evidence_storage_dir)
        return asyncio.run(
            process_evidence_extraction_pg(
                storage=storage,
                evidence_file_id=uuid.UUID(evidence_file_id),
            )
        )
    repo = LocalRelationalRepository(worker_settings.local_database_path)
    storage = LocalPrivateStorageAdapter(worker_settings.evidence_storage_dir)
    return process_evidence_extraction(
        repo=repo,
        storage=storage,
        evidence_file_id=evidence_file_id,
    )


def process_evidence_extraction(
    *,
    repo: LocalRelationalRepository,
    storage: LocalPrivateStorageAdapter,
    evidence_file_id: str,
) -> dict[str, Any]:
    """Execute idempotent extraction for a stored evidence file.

    Candidate facts are stored separately and are NEVER auto-confirmed.
    """

    doc = repo.execute_one(
        "SELECT * FROM evidence_files WHERE evidence_file_id = ?",
        (evidence_file_id,),
    )
    if not doc:
        return {"status": "skipped", "reason": "EVIDENCE_NOT_FOUND"}

    idempotency_key = f"extract:{evidence_file_id}"
    existing_job = repo.execute_one(
        "SELECT * FROM evidence_jobs WHERE idempotency_key = ?",
        (idempotency_key,),
    )
    if existing_job and existing_job["status"] in {"completed", "ocr_required", "ocr_unavailable"}:
        return {
            "status": existing_job["status"],
            "job_id": existing_job["job_id"],
            "idempotent_replay": True,
        }

    content = storage.read_bytes(str(doc["object_key"]))
    now = utc_now_iso()
    if content is None:
        return {"status": "failed", "reason": "STORED_FILE_MISSING"}

    case_row = repo.execute_one(
        "SELECT locale FROM cases WHERE case_id = ?",
        (doc["case_id"],),
    )
    locale = str(case_row["locale"]) if case_row else "en"

    result = run_evidence_extraction(
        content=content,
        media_type=str(doc["media_type"]),
        locale=locale,
    )

    job_id = str(existing_job["job_id"]) if existing_job else str(uuid.uuid4())
    if existing_job:
        repo.execute_write(
            """
            UPDATE evidence_jobs
            SET status = ?, attempt_count = attempt_count + 1, extractor_name = ?,
                safe_failure_code = ?, extracted_text_preview = ?, updated_at = ?, completed_at = ?
            WHERE job_id = ?
            """,
            (
                result.status,
                result.extractor_name,
                result.safe_failure_code,
                result.extracted_text[:800],
                now,
                now,
                job_id,
            ),
        )
    else:
        repo.execute_write(
            """
            INSERT INTO evidence_jobs (
                job_id, case_id, evidence_file_id, idempotency_key, status,
                attempt_count, extractor_name, safe_failure_code, extracted_text_preview,
                created_at, updated_at, completed_at
            ) VALUES (?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?, ?)
            """,
            (
                job_id,
                doc["case_id"],
                evidence_file_id,
                idempotency_key,
                result.status,
                result.extractor_name,
                result.safe_failure_code,
                result.extracted_text[:800],
                now,
                now,
                now,
            ),
        )

    for candidate in result.candidates:
        existing_fact = repo.execute_one(
            """
            SELECT fact_id FROM extracted_facts
            WHERE evidence_file_id = ? AND fact_type = ? AND candidate_value = ?
            """,
            (evidence_file_id, candidate.fact_type, candidate.candidate_value),
        )
        if not existing_fact:
            repo.execute_write(
                """
                INSERT INTO extracted_facts (
                    fact_id, case_id, evidence_file_id, fact_type, candidate_value,
                    confirmed_value, status, source_page_number, confidence, confirmed_at,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, NULL, 'candidate', ?, ?, NULL, ?, ?)
                """,
                (
                    str(uuid.uuid4()),
                    doc["case_id"],
                    evidence_file_id,
                    candidate.fact_type,
                    candidate.candidate_value,
                    candidate.source_page_number,
                    candidate.confidence,
                    now,
                    now,
                ),
            )

    return {
        "status": result.status,
        "job_id": job_id,
        "candidates_found": len(result.candidates),
        "idempotent_replay": False,
    }


@celery_application.task(
    name="theervu_worker.extract_evidence",
    bind=True,
    max_retries=worker_settings.task_max_retries,
    default_retry_delay=10,
)
def extract_evidence_task(self: Any, evidence_file_id: str) -> dict[str, Any]:
    """Celery task wrapper for idempotent evidence extraction."""

    if not worker_settings.local_database_path or not worker_settings.evidence_storage_dir:
        return {"status": "failed", "reason": "WORKER_STORAGE_NOT_CONFIGURED"}

    repo = LocalRelationalRepository(worker_settings.local_database_path)
    storage = LocalPrivateStorageAdapter(worker_settings.evidence_storage_dir)
    try:
        return process_evidence_extraction(
            repo=repo,
            storage=storage,
            evidence_file_id=evidence_file_id,
        )
    except Exception as exc:
        raise self.retry(exc=exc) from exc
