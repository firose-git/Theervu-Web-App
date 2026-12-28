"""Live PostgreSQL tests for worker, verified knowledge, admin env login, and legacy data."""

from __future__ import annotations

import sys
import uuid
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from theervu.api.application import application
from theervu.core.app_config import application_settings
from theervu.core.database_connection import (
    create_database_engine,
    create_database_session_factory,
)
from theervu.modules.cases.models import CaseIntakeDetail
from theervu.modules.knowledge.pg_rag_service import retrieve_pg_approved_knowledge

WORKER_SRC = Path(__file__).resolve().parents[3] / "worker" / "src"
if str(WORKER_SRC) not in sys.path:
    sys.path.insert(0, str(WORKER_SRC))

from theervu.modules.evidence.storage_adapter import LocalPrivateStorageAdapter  # noqa: E402
from theervu_worker.tasks.evidence_extraction_task import (  # noqa: E402
    process_evidence_extraction_pg,
)


@pytest.mark.asyncio
async def test_verified_knowledge_and_legacy_reconciliation_on_postgresql() -> None:
    """Verify published official knowledge (EN/TA/mixed) and reconciled legacy case exist."""

    if application_settings.database_url is None:
        pytest.skip("DATABASE_URL is not configured.")

    engine = create_database_engine()
    assert engine is not None
    session_factory = create_database_session_factory(engine)
    try:
        async with session_factory() as session:
            # 1. Verify reconciled legacy case THV-2026-00941A exists
            legacy_case = (
                await session.execute(
                    select(CaseIntakeDetail).where(
                        CaseIntakeDetail.case_reference == "THV-2026-00941A"
                    )
                )
            ).scalar_one_or_none()
            assert legacy_case is not None

            # 2. Verify published official sources answer EN, TA, and mixed queries
            en_res = await retrieve_pg_approved_knowledge(
                session,
                query="National Consumer Helpline 1915 refund",
                category_code="refund_replacement",
                jurisdiction_code="IN-TN",
                locale="en",
            )
            assert en_res.abstained is False
            assert any(
                "consumerhelpline.gov.in" in s.official_url for s in en_res.applicable_sources
            )

            ta_res = await retrieve_pg_approved_knowledge(
                session,
                query="நுகர்வோர் புகார் பணம் திரும்ப 1915",
                category_code="refund_replacement",
                jurisdiction_code="IN-TN",
                locale="ta",
            )
            assert ta_res.abstained is False

            mix_res = await retrieve_pg_approved_knowledge(
                session,
                query="e-jagriti மாவட்ட நுகர்வோர் ஆணையம்",
                category_code="defective_product",
                jurisdiction_code="IN-TN",
                locale="ta",
            )
            assert mix_res.abstained is False
            assert any("e-jagriti.gov.in" in s.official_url for s in mix_res.applicable_sources)
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_pg_worker_missing_evidence_safe_skip(tmp_path: Path) -> None:
    """Verify PostgreSQL worker safely skips unknown evidence IDs without crashing."""

    if application_settings.database_url is None:
        pytest.skip("DATABASE_URL is not configured.")

    storage = LocalPrivateStorageAdapter(tmp_path / "pg_worker_storage")
    res = await process_evidence_extraction_pg(
        storage=storage,
        evidence_file_id=uuid.uuid4(),
    )
    assert res["status"] == "skipped"


@pytest.mark.asyncio
async def test_admin_env_login_rbac_and_logout_on_postgresql() -> None:
    """Verify env-configured admin login, /admin/overview, /admin/auth/me, and logout."""

    if (
        application_settings.database_url is None
        or application_settings.admin_email is None
        or application_settings.admin_password is None
    ):
        pytest.skip("DATABASE_URL or ADMIN credentials not configured.")

    async with application.router.lifespan_context(application):
        transport = ASGITransport(app=application)
        async with AsyncClient(transport=transport, base_url="http://localhost") as client:
            # 1. Wrong password fails
            bad = await client.post(
                "/api/v1/admin/auth/login",
                json={
                    "email": application_settings.admin_email,
                    "password": "WrongAdminPassword#999",
                },
            )
            assert bad.status_code == 401

            # 2. Valid env credentials succeed
            ok = await client.post(
                "/api/v1/admin/auth/login",
                json={
                    "email": application_settings.admin_email,
                    "password": application_settings.admin_password.get_secret_value(),
                },
            )
            assert ok.status_code == 200
            assert ok.json()["admin"]["role"] == "super_admin"

            # 3. /admin/auth/me & /admin/overview work with admin cookie
            me = await client.get("/api/v1/admin/auth/me")
            assert me.status_code == 200

            ov = await client.get("/api/v1/admin/overview")
            assert ov.status_code == 200
            assert ov.json()["metrics"]["published_sources"] >= 4

            # 4. Logout clears admin session
            lo = await client.post("/api/v1/admin/auth/logout")
            assert lo.status_code == 200

            me_after = await client.get("/api/v1/admin/auth/me")
            assert me_after.status_code == 401
