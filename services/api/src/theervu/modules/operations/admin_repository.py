"""Async PostgreSQL repository for RBAC admin governance, knowledge, rules, and audit."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from theervu.modules.cases.models import CaseIntakeDetail, CaseRecord
from theervu.modules.classification.models import IssueCategory
from theervu.modules.identity.auth_repository import record_pg_audit
from theervu.modules.identity.models import (
    IdentityRole,
    IdentityUser,
    IdentityUserProfile,
    IdentityUserRole,
)
from theervu.modules.knowledge.models import (
    KnowledgeChunk,
    KnowledgeRule,
    KnowledgeSource,
    KnowledgeSourceReview,
    KnowledgeSourceVersion,
)
from theervu.modules.operations.models import AuditLogEntry, SystemSetting, UserFeedback


async def get_pg_admin_overview(session: AsyncSession) -> dict[str, Any]:
    """Compute real live PostgreSQL metrics for the admin dashboard."""

    total_users = int(
        (await session.execute(select(func.count()).select_from(IdentityUser))).scalar_one() or 0
    )
    total_cases = int(
        (await session.execute(select(func.count()).select_from(CaseRecord))).scalar_one() or 0
    )
    published_sources = int(
        (
            await session.execute(
                select(func.count())
                .select_from(KnowledgeSource)
                .where(KnowledgeSource.status.in_(("published", "approved", "verified")))
            )
        ).scalar_one()
        or 0
    )
    pending_reviews = int(
        (
            await session.execute(
                select(func.count())
                .select_from(UserFeedback)
                .where(UserFeedback.moderation_status == "pending")
            )
        ).scalar_one()
        or 0
    )
    active_rules = int(
        (
            await session.execute(
                select(func.count())
                .select_from(KnowledgeRule)
                .where(KnowledgeRule.status.in_(("published", "approved")))
            )
        ).scalar_one()
        or 0
    )
    return {
        "metrics": {
            "total_users": total_users,
            "total_cases": total_cases,
            "published_sources": published_sources,
            "pending_reviews": pending_reviews,
            "active_rules": active_rules,
        }
    }


async def list_pg_admin_users(session: AsyncSession) -> list[dict[str, Any]]:
    """List users without password hashes for admin visibility."""

    stmt = (
        select(IdentityUser, IdentityUserProfile)
        .join(IdentityUserProfile, IdentityUser.user_id == IdentityUserProfile.user_id)
        .order_by(IdentityUser.created_at.desc())
        .limit(200)
    )
    rows = (await session.execute(stmt)).all()
    items: list[dict[str, Any]] = []
    for user, profile in rows:
        cnt = int(
            (
                await session.execute(
                    select(func.count())
                    .select_from(CaseRecord)
                    .where(CaseRecord.owner_user_id == user.user_id)
                )
            ).scalar_one()
            or 0
        )
        items.append(
            {
                "id": str(user.user_id),
                "full_name": profile.full_name,
                "email": profile.email,
                "preferred_locale": user.preferred_locale,
                "role": "user",
                "is_active": profile.is_active,
                "case_count": cnt,
                "created_at": user.created_at.isoformat(),
            }
        )
    return items


async def list_pg_admin_cases(session: AsyncSession) -> list[dict[str, Any]]:
    """List cases across users for authorised staff triage."""

    stmt = (
        select(CaseRecord, CaseIntakeDetail)
        .join(CaseIntakeDetail, CaseRecord.case_id == CaseIntakeDetail.case_id)
        .order_by(CaseRecord.updated_at.desc())
        .limit(200)
    )
    rows = (await session.execute(stmt)).all()
    return [
        {
            "id": intake.case_reference,
            "case_id": str(rec.case_id),
            "title": intake.title,
            "category": rec.category or "",
            "locale": rec.locale,
            "status": rec.status,
            "updated_at": rec.updated_at.isoformat(),
            "created_at": rec.created_at.isoformat(),
        }
        for rec, intake in rows
    ]


async def list_pg_categories(session: AsyncSession) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            select(IssueCategory).order_by(IssueCategory.category_code.asc())
        )
    ).scalars().all()
    return [
        {
            "id": str(c.issue_category_id),
            "category_code": c.category_code,
            "name_en": c.category_name_en,
            "name_ta": c.category_name_ta,
            "jurisdiction_code": c.jurisdiction_code,
            "active": bool(c.is_active),
        }
        for c in rows
    ]


async def list_pg_knowledge_sources(session: AsyncSession) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            select(KnowledgeSource).order_by(KnowledgeSource.updated_at.desc())
        )
    ).scalars().all()
    return [
        {
            "id": str(s.knowledge_source_id),
            "title": s.source_title,
            "publisher": s.publisher_name,
            "official_url": s.source_url,
            "jurisdiction_code": s.jurisdiction_code,
            "version_label": s.version_label,
            "status": s.status,
            "last_checked_at": s.last_checked_at.isoformat() if s.last_checked_at else None,
            "review_by_date": s.review_by_date.isoformat() if s.review_by_date else None,
        }
        for s in rows
    ]


async def create_pg_knowledge_source(
    session: AsyncSession,
    *,
    title: str,
    publisher: str,
    official_url: str,
    jurisdiction_code: str,
    category_code: str,
    excerpt_en: str,
    actor_email: str,
) -> KnowledgeSource:
    """Create a draft knowledge source, version snapshot, and optional chunk."""

    src = KnowledgeSource(
        knowledge_source_id=uuid.uuid4(),
        jurisdiction_code=jurisdiction_code,
        source_title=title,
        source_url=official_url,
        publisher_name=publisher,
        owner_reference=actor_email,
        version_label="v1.0",
        status="draft",
    )
    session.add(src)
    await session.flush()

    if excerpt_en.strip():
        session.add(
            KnowledgeSourceVersion(
                knowledge_source_version_id=uuid.uuid4(),
                knowledge_source_id=src.knowledge_source_id,
                version_label="v1.0",
                locale="en",
                content_body=excerpt_en.strip(),
                status="draft",
            )
        )
        session.add(
            KnowledgeChunk(
                knowledge_chunk_id=uuid.uuid4(),
                knowledge_source_id=src.knowledge_source_id,
                category_code=category_code,
                jurisdiction_code=jurisdiction_code,
                locale="en",
                excerpt_text=excerpt_en.strip(),
                keywords_text=f"{title} {category_code}",
            )
        )

    await record_pg_audit(
        session,
        actor_type="admin",
        actor_identifier=actor_email,
        action_code="KNOWLEDGE_SOURCE_CREATED",
        detail_summary=f"{title[:80]} (draft)",
    )
    await session.commit()
    await session.refresh(src)
    return src


async def update_pg_knowledge_source_status(
    session: AsyncSession,
    *,
    source_id: uuid.UUID,
    new_status: str,
    actor_email: str,
) -> KnowledgeSource | None:
    src = (
        await session.execute(
            select(KnowledgeSource).where(KnowledgeSource.knowledge_source_id == source_id)
        )
    ).scalar_one_or_none()
    if src is None:
        return None
    src.status = new_status
    if new_status in {"approved", "published"}:
        src.reviewer_reference = actor_email
        src.last_checked_at = datetime.now(UTC)
    session.add(
        KnowledgeSourceReview(
            knowledge_source_review_id=uuid.uuid4(),
            knowledge_source_id=src.knowledge_source_id,
            reviewer_actor=actor_email,
            decision=new_status,
        )
    )
    await record_pg_audit(
        session,
        actor_type="admin",
        actor_identifier=actor_email,
        action_code="KNOWLEDGE_STATUS_UPDATED",
        detail_summary=f"{source_id} -> {new_status}",
    )
    await session.commit()
    await session.refresh(src)
    return src


async def list_pg_resolution_rules(session: AsyncSession) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            select(KnowledgeRule, IssueCategory)
            .join(
                IssueCategory,
                KnowledgeRule.issue_category_id == IssueCategory.issue_category_id,
            )
            .order_by(KnowledgeRule.updated_at.desc())
        )
    ).all()
    return [
        {
            "id": str(rule.knowledge_rule_id),
            "rule_key": rule.rule_key,
            "category_code": cat.category_code,
            "version_number": rule.version_number,
            "status": rule.status,
            "definition": dict(rule.rule_definition or {}),
        }
        for rule, cat in rows
    ]


async def create_pg_resolution_rule(
    session: AsyncSession,
    *,
    title: str,
    category_code: str,
    version_number: int,
    route_name: str,
    official_url: str,
    actor_email: str,
) -> KnowledgeRule:
    cat = (
        await session.execute(
            select(IssueCategory).where(IssueCategory.category_code == category_code)
        )
    ).scalar_one_or_none()
    if cat is None:
        cat = IssueCategory(
            issue_category_id=uuid.uuid4(),
            jurisdiction_code="IN-TN",
            category_code=category_code,
            category_name_en=category_code.replace("_", " ").title(),
            category_name_ta=category_code,
            is_active=True,
        )
        session.add(cat)
        await session.flush()

    rule_key = f"rule_{category_code}_v{version_number}_{uuid.uuid4().hex[:6]}"
    rule = KnowledgeRule(
        knowledge_rule_id=uuid.uuid4(),
        issue_category_id=cat.issue_category_id,
        rule_key=rule_key,
        jurisdiction_code="IN-TN",
        version_number=version_number,
        effective_from=date.today(),
        status="draft",
        rule_definition={
            "title": title,
            "route_name": route_name,
            "official_url": official_url,
            "required_facts": [],
            "recommended_evidence": [],
            "next_steps": [],
        },
    )
    session.add(rule)
    await record_pg_audit(
        session,
        actor_type="admin",
        actor_identifier=actor_email,
        action_code="RESOLUTION_RULE_CREATED",
        detail_summary=f"{rule_key} (draft)",
    )
    await session.commit()
    await session.refresh(rule)
    return rule


async def list_pg_audit_logs(session: AsyncSession, limit: int = 100) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            select(AuditLogEntry).order_by(AuditLogEntry.created_at.desc()).limit(limit)
        )
    ).scalars().all()
    return [
        {
            "id": str(r.audit_log_id),
            "actor_type": r.actor_type,
            "actor_email": r.actor_identifier,
            "action": r.action_code,
            "detail": r.detail_summary,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


async def get_pg_site_settings(session: AsyncSession) -> dict[str, Any]:
    row = (
        await session.execute(
            select(SystemSetting).where(SystemSetting.setting_key == "site")
        )
    ).scalar_one_or_none()
    if row is None:
        return {
            "platform_name": "THEERVU",
            "hero_announcement": "Every problem deserves a solution",
            "default_language": "en",
            "maintenance_notice": "",
        }
    return dict(row.setting_value or {})


async def upsert_pg_site_settings(
    session: AsyncSession, *, values: dict[str, Any], actor_email: str
) -> dict[str, Any]:
    row = (
        await session.execute(
            select(SystemSetting).where(SystemSetting.setting_key == "site")
        )
    ).scalar_one_or_none()
    if row is None:
        row = SystemSetting(
            system_setting_id=uuid.uuid4(),
            setting_key="site",
            setting_value=values,
        )
        session.add(row)
    else:
        row.setting_value = values
    await record_pg_audit(
        session,
        actor_type="admin",
        actor_identifier=actor_email,
        action_code="SITE_SETTINGS_UPDATED",
        detail_summary=f"Updated platform settings ({values.get('default_language')})",
    )
    await session.commit()
    return values


async def get_pg_staff_role(session: AsyncSession, email: str) -> tuple[str, str, str] | None:
    """Return (user_id, password_hash, role_code) for active staff account if present."""

    stmt = (
        select(IdentityUser, IdentityUserProfile, IdentityRole)
        .join(IdentityUserProfile, IdentityUser.user_id == IdentityUserProfile.user_id)
        .join(IdentityUserRole, IdentityUser.user_id == IdentityUserRole.user_id)
        .join(IdentityRole, IdentityUserRole.role_id == IdentityRole.role_id)
        .where(IdentityUserProfile.email == email, IdentityUserProfile.is_active.is_(True))
    )
    row = (await session.execute(stmt)).first()
    if row is None:
        return None
    user, profile, role = row[0], row[1], row[2]
    return str(user.user_id), profile.password_hash, role.role_code
