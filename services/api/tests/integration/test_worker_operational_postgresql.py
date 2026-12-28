"""Operational PostgreSQL worker tests: job execution, facts, idempotency, and failure."""

from __future__ import annotations

import sys
import uuid
from pathlib import Path

import pytest
from sqlalchemy import delete, select

from theervu.core.app_config import application_settings
from theervu.core.database_connection import (
    create_database_engine,
    create_database_session_factory,
)
from theervu.modules.cases.models import CaseIntakeDetail, CaseRecord
from theervu.modules.evidence.models import (
    EvidenceFile,
    EvidenceProcessingJob,
    ExtractedFact,
)
from theervu.modules.evidence.storage_adapter import LocalPrivateStorageAdapter
from theervu.modules.identity.models import IdentityUser, IdentityUserProfile

WORKER_SRC = Path(__file__).resolve().parents[3] / "worker" / "src"
if str(WORKER_SRC) not in sys.path:
    sys.path.insert(0, str(WORKER_SRC))

from theervu_worker.tasks.evidence_extraction_task import (  # noqa: E402
    process_evidence_extraction_pg,
)


@pytest.mark.asyncio
async def test_postgresql_worker_execution_idempotency_and_failure(tmp_path: Path) -> None:
    """Verify PostgreSQL worker runs a job, saves facts, and replays idempotently."""

    if application_settings.database_url is None:
        pytest.skip("DATABASE_URL is not configured.")

    engine = create_database_engine()
    assert engine is not None
    session_factory = create_database_session_factory(engine)
    storage = LocalPrivateStorageAdapter(tmp_path / "pg_worker_ops")

    suffix = uuid.uuid4().hex[:8]
    user_id = uuid.uuid4()
    case_id = uuid.uuid4()
    doc_id = uuid.uuid4()
    missing_doc_id = uuid.uuid4()

    try:
        stored = storage.save_bytes(
            original_filename="invoice.txt",
            declared_media_type="text/plain",
            content=b"Order: ORD-WKR-777\nAmount: Rs. 1499\nDate: 2026-12-20\n",
        )

        async with session_factory() as session:
            session.add(
                IdentityUser(
                    user_id=user_id,
                    auth_subject=f"worker-test:{suffix}",
                    preferred_locale="en",
                )
            )
            await session.flush()
            session.add(
                IdentityUserProfile(
                    user_profile_id=uuid.uuid4(),
                    user_id=user_id,
                    email=f"worker-{suffix}@theervu.local",
                    full_name="Worker Test",
                    password_hash="scrypt:test:hash",
                    is_active=True,
                )
            )
            session.add(
                CaseRecord(
                    case_id=case_id,
                    owner_user_id=user_id,
                    locale="en",
                    jurisdiction="IN-TN",
                    category="refund_replacement",
                    status="submitted",
                )
            )
            await session.flush()
            session.add(
                CaseIntakeDetail(
                    case_intake_detail_id=uuid.uuid4(),
                    case_id=case_id,
                    case_reference=f"THV-WKR-{suffix}",
                    title="Worker operational test",
                    problem_description="Testing PostgreSQL worker extraction.",
                )
            )
            session.add(
                EvidenceFile(
                    evidence_file_id=doc_id,
                    case_id=case_id,
                    object_key=stored.object_key,
                    original_filename=stored.safe_filename,
                    media_type=stored.media_type,
                    file_size_bytes=stored.size_bytes,
                    checksum_sha256=stored.checksum_sha256,
                    status="validated",
                )
            )
            session.add(
                EvidenceFile(
                    evidence_file_id=missing_doc_id,
                    case_id=case_id,
                    object_key="missing/does-not-exist.txt",
                    original_filename="missing.txt",
                    media_type="text/plain",
                    file_size_bytes=10,
                    checksum_sha256="0" * 64,
                    status="validated",
                )
            )
            await session.commit()

        # 1. First execution -> completed + candidate facts saved
        first = await process_evidence_extraction_pg(storage=storage, evidence_file_id=doc_id)
        assert first["status"] == "completed"
        assert first["idempotent_replay"] is False
        assert first["candidates_found"] >= 1

        # 2. Second execution -> idempotent replay (no duplicate job/facts)
        second = await process_evidence_extraction_pg(storage=storage, evidence_file_id=doc_id)
        assert second["status"] == "completed"
        assert second["idempotent_replay"] is True
        assert second["job_id"] == first["job_id"]

        # 3. Verify PostgreSQL job and candidate facts exist
        async with session_factory() as verify_session:
            jobs = (
                await verify_session.execute(
                    select(EvidenceProcessingJob).where(
                        EvidenceProcessingJob.evidence_file_id == doc_id
                    )
                )
            ).scalars().all()
            assert len(jobs) == 1
            assert jobs[0].status == "completed"

            facts = (
                await verify_session.execute(
                    select(ExtractedFact).where(ExtractedFact.evidence_file_id == doc_id)
                )
            ).scalars().all()
            assert len(facts) >= 1
            assert all(f.status == "candidate" for f in facts)

        # 4. Missing stored file -> safe failure status
        fail_res = await process_evidence_extraction_pg(
            storage=storage,
            evidence_file_id=missing_doc_id,
        )
        assert fail_res["status"] == "failed"
        assert fail_res["reason"] == "STORED_FILE_MISSING"
    finally:
        async with session_factory() as cleanup:
            await cleanup.execute(delete(ExtractedFact).where(ExtractedFact.case_id == case_id))
            await cleanup.execute(
                delete(EvidenceProcessingJob).where(EvidenceProcessingJob.case_id == case_id)
            )
            await cleanup.execute(delete(EvidenceFile).where(EvidenceFile.case_id == case_id))
            await cleanup.execute(
                delete(CaseIntakeDetail).where(CaseIntakeDetail.case_id == case_id)
            )
            await cleanup.execute(delete(CaseRecord).where(CaseRecord.case_id == case_id))
            await cleanup.execute(
                delete(IdentityUserProfile).where(IdentityUserProfile.user_id == user_id)
            )
            await cleanup.execute(delete(IdentityUser).where(IdentityUser.user_id == user_id))
            await cleanup.commit()
        await engine.dispose()
