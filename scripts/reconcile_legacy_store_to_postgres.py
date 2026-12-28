"""Safely backup and reconcile apps/web/.data/theervu-store.json into PostgreSQL (theervu_dev).

Never deletes or overwrites the original JSON file or uploaded evidence.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import shutil
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "api" / "src"))

from sqlalchemy import select
from theervu.core.app_config import application_settings
from theervu.core.database_connection import (
    create_database_engine,
    create_database_session_factory,
)
from theervu.modules.cases.models import CaseIntakeDetail, CaseRecord
from theervu.modules.classification.models import IssueCategory
from theervu.modules.evidence.models import EvidenceFile, EvidenceProcessingJob
from theervu.modules.identity.models import IdentityUser, IdentityUserProfile
from theervu.modules.knowledge.models import KnowledgeSource
from theervu.modules.operations.models import AuditLogEntry, UserNotification


def _parse_dt(raw: str | None) -> datetime:
    if not raw:
        return datetime.now(UTC)
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return datetime.now(UTC)


async def reconcile() -> None:
    store_path = ROOT / "apps" / "web" / ".data" / "theervu-store.json"
    uploads_dir = ROOT / "apps" / "web" / ".data" / "uploads"
    backup_dir = ROOT / "apps" / "web" / ".data" / "backup-20261228"
    backup_dir.mkdir(parents=True, exist_ok=True)

    if not store_path.exists():
        print("LEGACY_STORE: not found")
        return

    shutil.copy2(store_path, backup_dir / "theervu-store.json")
    if uploads_dir.exists():
        shutil.copytree(uploads_dir, backup_dir / "uploads", dirs_exist_ok=True)
    print("BACKUP_CREATED:", backup_dir)

    data = json.loads(store_path.read_text(encoding="utf-8"))
    engine = create_database_engine()
    if engine is None:
        raise RuntimeError("DATABASE_URL is not configured.")
    session_factory = create_database_session_factory(engine)

    evidence_dir = Path(application_settings.evidence_storage_dir)
    evidence_dir.mkdir(parents=True, exist_ok=True)

    stats = {
        "users": 0,
        "cases": 0,
        "documents": 0,
        "notifications": 0,
        "categories": 0,
        "audit_logs": 0,
        "pending_sources": 0,
    }

    try:
        async with session_factory() as session:
            # 1. Categories
            for cat in data.get("categories", []):
                code = str(cat.get("id") or cat.get("nameEn", "")).lower().replace(" ", "_")[:60]
                existing_cat = (
                    await session.execute(
                        select(IssueCategory).where(
                            IssueCategory.jurisdiction_code == "IN-TN",
                            IssueCategory.category_code == code,
                        )
                    )
                ).scalar_one_or_none()
                if existing_cat is None:
                    session.add(
                        IssueCategory(
                            issue_category_id=uuid.uuid4(),
                            jurisdiction_code="IN-TN",
                            category_code=code,
                            category_name_en=str(cat.get("nameEn") or code),
                            category_name_ta=str(cat.get("nameTa") or code),
                            is_active=bool(cat.get("active", True)),
                        )
                    )
                    stats["categories"] += 1

            # 2. Users
            user_map: dict[str, uuid.UUID] = {}
            for u in data.get("users", []):
                uid = uuid.UUID(str(u["id"]))
                email = str(u["email"]).strip().lower()
                user_map[str(u["id"])] = uid
                existing_user = (
                    await session.execute(
                        select(IdentityUser).where(IdentityUser.user_id == uid)
                    )
                ).scalar_one_or_none()
                if existing_user is None:
                    session.add(
                        IdentityUser(
                            user_id=uid,
                            auth_subject=f"legacy-json:{uid}",
                            preferred_locale=str(u.get("preferredLocale") or "en"),
                        )
                    )
                    await session.flush()
                    session.add(
                        IdentityUserProfile(
                            user_profile_id=uuid.uuid4(),
                            user_id=uid,
                            email=email,
                            full_name=str(u.get("fullName") or "User"),
                            password_hash=str(u["passwordHash"]),
                            is_active=True,
                            notification_preferences={"case_updates": True, "security_alerts": True},
                        )
                    )
                    stats["users"] += 1

            # 3. Cases
            case_map: dict[str, uuid.UUID] = {}
            for c in data.get("cases", []):
                ref = str(c["id"])
                owner_uid = user_map.get(str(c["userId"]))
                if owner_uid is None:
                    continue
                existing_intake = (
                    await session.execute(
                        select(CaseIntakeDetail).where(CaseIntakeDetail.case_reference == ref)
                    )
                ).scalar_one_or_none()
                if existing_intake is not None:
                    case_map[ref] = existing_intake.case_id
                    continue
                case_uuid = uuid.uuid4()
                case_map[ref] = case_uuid
                session.add(
                    CaseRecord(
                        case_id=case_uuid,
                        owner_user_id=owner_uid,
                        guest_session_id=None,
                        locale="en",
                        jurisdiction="IN-TN",
                        category=str(c.get("category") or "refund_replacement"),
                        status=str(c.get("status") or "draft"),
                    )
                )
                await session.flush()
                session.add(
                    CaseIntakeDetail(
                        case_intake_detail_id=uuid.uuid4(),
                        case_id=case_uuid,
                        case_reference=ref,
                        title=str(c.get("title") or "Legacy Case"),
                        problem_description=str(c.get("description") or ""),
                        currency_code="INR",
                        expected_outcome=str(c.get("expectedOutcome") or "") or None,
                        guided_answers={
                            "category_label": str(c.get("category") or ""),
                            "amount": str(c.get("amount") or ""),
                            "incident_date": str(c.get("incidentDate") or ""),
                            "legacy_migrated": True,
                        },
                    )
                )
                stats["cases"] += 1

            # 4. Documents
            for d in data.get("documents", []):
                case_uuid = case_map.get(str(d.get("caseId")))
                if case_uuid is None:
                    continue
                stored_name = str(d.get("storedFileName") or d.get("storedName") or "").strip()
                if not stored_name:
                    continue
                src_file = uploads_dir / stored_name
                if not src_file.is_file():
                    continue
                obj_key = f"legacy/{stored_name}"
                existing_doc = (
                    await session.execute(
                        select(EvidenceFile).where(EvidenceFile.object_key == obj_key)
                    )
                ).scalar_one_or_none()
                if existing_doc is not None:
                    continue
                dest = evidence_dir / obj_key
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_file, dest)
                raw_bytes = dest.read_bytes()
                sha = hashlib.sha256(raw_bytes).hexdigest()
                doc_uuid = uuid.uuid4()
                session.add(
                    EvidenceFile(
                        evidence_file_id=doc_uuid,
                        case_id=case_uuid,
                        object_key=obj_key,
                        original_filename=str(d.get("originalName") or stored_name),
                        media_type=str(d.get("mimeType") or "application/octet-stream"),
                        file_size_bytes=len(raw_bytes),
                        checksum_sha256=sha,
                        status="validated",
                        validated_at=_parse_dt(d.get("uploadedAt")),
                    )
                )
                await session.flush()
                session.add(
                    EvidenceProcessingJob(
                        evidence_processing_job_id=uuid.uuid4(),
                        case_id=case_uuid,
                        evidence_file_id=doc_uuid,
                        idempotency_key=f"extract:{doc_uuid}",
                        status="ocr_unavailable",
                        attempt_count=1,
                        extractor_name="legacy_import",
                        safe_failure_code="OCR_PROVIDER_NOT_CONFIGURED",
                        completed_at=datetime.now(UTC),
                    )
                )
                stats["documents"] += 1

            # 5. Notifications
            for n in data.get("notifications", []):
                notif_uuid = uuid.UUID(str(n["id"]))
                owner_uid = user_map.get(str(n["userId"]))
                if owner_uid is None:
                    continue
                existing_n = (
                    await session.execute(
                        select(UserNotification).where(UserNotification.notification_id == notif_uuid)
                    )
                ).scalar_one_or_none()
                if existing_n is None:
                    session.add(
                        UserNotification(
                            notification_id=notif_uuid,
                            user_id=owner_uid,
                            kind=str(n.get("kind") or "case"),
                            title=str(n.get("title") or "Notification"),
                            message=str(n.get("message") or ""),
                            target_path=str(n.get("href") or "") or None,
                            is_read=bool(n.get("read", False)),
                        )
                    )
                    stats["notifications"] += 1

            # 6. Pending legacy knowledge sources (kept unapproved)
            for k in data.get("knowledgeSources", []):
                src_url = str(k.get("officialUrl") or f"pending://legacy/{k.get('id')}")
                existing_ks = (
                    await session.execute(
                        select(KnowledgeSource).where(
                            KnowledgeSource.source_url == src_url,
                            KnowledgeSource.version_label == "legacy-v1",
                        )
                    )
                ).scalar_one_or_none()
                if existing_ks is None:
                    session.add(
                        KnowledgeSource(
                            knowledge_source_id=uuid.uuid4(),
                            jurisdiction_code="IN-TN",
                            source_title=str(k.get("title") or "Legacy Source"),
                            source_url=src_url,
                            publisher_name=str(k.get("authority") or "Pending Verification"),
                            owner_reference="legacy-reconciliation",
                            version_label="legacy-v1",
                            status="pending_verification",
                        )
                    )
                    stats["pending_sources"] += 1

            # 7. Audit logs (import if empty or not already imported)
            for a in data.get("auditLogs", []):
                aid = uuid.UUID(str(a["id"]))
                existing_a = (
                    await session.execute(
                        select(AuditLogEntry).where(AuditLogEntry.audit_log_id == aid)
                    )
                ).scalar_one_or_none()
                if existing_a is None:
                    session.add(
                        AuditLogEntry(
                            audit_log_id=aid,
                            actor_type=str(a.get("actorType") or "system"),
                            actor_identifier=str(a.get("actorEmail") or "system"),
                            action_code=str(a.get("action") or "LEGACY_EVENT"),
                            detail_summary=str(a.get("detail") or "")[:500],
                            created_at=_parse_dt(a.get("createdAt")),
                        )
                    )
                    stats["audit_logs"] += 1

            await session.commit()
    finally:
        await engine.dispose()

    print("RECONCILIATION_STATS:", json.dumps(stats))


if __name__ == "__main__":
    asyncio.run(reconcile())
