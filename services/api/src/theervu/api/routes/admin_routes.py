"""Server-side RBAC admin authentication, governance, knowledge, rules, and audit routes."""

from __future__ import annotations

import json
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select

from theervu.api.dependencies.auth_dependencies import (
    _extract_token,
    admin_auth_rate_limiter,
    get_current_admin_claims,
    get_repository,
    require_admin_permission,
)
from theervu.core.app_config import application_settings
from theervu.core.local_repository import LocalRelationalRepository, utc_future_iso, utc_now_iso
from theervu.core.security import (
    ADMIN_ROLES,
    SessionClaims,
    create_signed_token,
    hash_password,
    hash_token,
    validate_email,
    validate_password_strength,
    verify_env_admin_credentials,
    verify_password,
)
from theervu.modules.cases.models import CaseIntakeDetail, CaseRecord
from theervu.modules.classification.models import IssueCategory
from theervu.modules.identity.auth_repository import (
    create_pg_auth_session,
    get_user_by_email,
    record_pg_audit,
    revoke_pg_auth_session,
)
from theervu.modules.identity.models import (
    IdentityRole,
    IdentityUser,
    IdentityUserProfile,
    IdentityUserRole,
)
from theervu.modules.knowledge.models import KnowledgeRule
from theervu.modules.operations.admin_repository import (
    create_pg_knowledge_source,
    create_pg_resolution_rule,
    get_pg_admin_overview,
    get_pg_site_settings,
    get_pg_staff_role,
    list_pg_admin_cases,
    list_pg_admin_users,
    list_pg_audit_logs,
    list_pg_categories,
    list_pg_knowledge_sources,
    list_pg_resolution_rules,
    update_pg_knowledge_source_status,
    upsert_pg_site_settings,
)
from theervu.modules.operations.models import UserFeedback
from theervu.modules.operations.notifications_repository import create_user_notification

admin_router = APIRouter(prefix="/admin", tags=["Admin"])


class AdminLoginRequest(BaseModel):
    email: str
    password: str = Field(min_length=1)


class AdminCaseStatusRequest(BaseModel):
    case_id: str = Field(min_length=1)
    status: str = Field(
        pattern="^(draft|submitted|in_review|needs_info|guidance_ready|prepared|resolved|closed)$"
    )


class CategoryCreateRequest(BaseModel):
    name_en: str = Field(min_length=2, max_length=100)
    name_ta: str = Field(default="", max_length=100)
    description: str = Field(min_length=4, max_length=240)


class CategoryPatchRequest(BaseModel):
    id: str = Field(min_length=1)
    active: bool


class KnowledgeCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    publisher: str = Field(default="Official Source", max_length=150)
    jurisdiction_code: str = Field(default="IN-TN", max_length=32)
    category_code: str = Field(default="refund_replacement", max_length=60)
    official_url: str = Field(min_length=8, max_length=500)
    excerpt_en: str = Field(default="", max_length=1200)


class KnowledgeStatusRequest(BaseModel):
    id: str = Field(min_length=1)
    status: str = Field(pattern="^(draft|submitted|reviewed|approved|published|expired|withdrawn)$")


class RuleCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    category_code: str = Field(min_length=2, max_length=80)
    version_number: int = Field(default=1, ge=1)
    route_name: str = Field(min_length=3, max_length=200)
    official_url: str = Field(default="https://consumerhelpline.gov.in", max_length=500)


class RuleStatusRequest(BaseModel):
    id: str = Field(min_length=1)
    status: str = Field(pattern="^(draft|tested|reviewed|approved|published|retired)$")


class ReviewPatchRequest(BaseModel):
    id: str = Field(min_length=1)
    status: str = Field(pattern="^(pending|approved|rejected)$")


class SettingsPatchRequest(BaseModel):
    platform_name: str = Field(min_length=2, max_length=40)
    hero_announcement: str = Field(min_length=3, max_length=160)
    default_language: str = Field(pattern="^(en|ta)$")
    maintenance_notice: str = Field(default="", max_length=240)


class StaffCreateRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: str
    password: str
    role_code: str = Field(pattern="^(content_manager|knowledge_reviewer|support_operator)$")


def _set_admin_cookie(response: Response, token: str, request: Request) -> None:
    is_secure = (
        application_settings.environment == "production" or request.url.scheme == "https"
    )
    response.set_cookie(
        key="theervu_admin_session",
        value=token,
        httponly=True,
        samesite="lax",
        secure=is_secure,
        max_age=60 * 60 * 24,
        path="/",
    )


@admin_router.post("/auth/login")
async def admin_login(
    payload: AdminLoginRequest,
    request: Request,
    response: Response,
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Authenticate an env-configured Super Admin or staff RBAC account."""

    client_key = request.client.host if request.client else "unknown"
    if not admin_auth_rate_limiter.allow(f"admin_login:{client_key}"):
        raise HTTPException(status_code=429)

    try:
        email = validate_email(payload.email)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_EMAIL", "message": str(exc)},
        ) from exc

    session_factory = getattr(request.app.state, "database_session_factory", None)
    env_ok, env_reason = verify_env_admin_credentials(email, payload.password)
    if env_ok:
        token = create_signed_token(
            subject_id="env-super-admin",
            email=env_reason,
            full_name="Super Admin",
            role="super_admin",
            ttl_seconds=60 * 60 * 24,
        )
        _set_admin_cookie(response, token, request)
        if session_factory is not None:
            async with session_factory() as db_session:
                await create_pg_auth_session(
                    db_session,
                    user_id=None,
                    token_hash=hash_token(token),
                    role_code="super_admin",
                    ttl_days=1,
                )
                await record_pg_audit(
                    db_session,
                    actor_type="admin",
                    actor_identifier=env_reason,
                    action_code="ADMIN_LOGIN",
                    detail_summary="Authenticated Super Admin via server environment",
                )
                await db_session.commit()
        else:
            repo.record_audit(
                actor_type="admin",
                actor_email=env_reason,
                action="ADMIN_LOGIN",
                detail="Authenticated Super Admin via server environment",
            )
        return {
            "admin": {"email": env_reason, "name": "Super Admin", "role": "super_admin"},
            "access_token": token,
        }

    if session_factory is not None:
        async with session_factory() as db_session:
            staff_pg = await get_pg_staff_role(db_session, email)
            if (
                staff_pg is not None
                and staff_pg[2] in ADMIN_ROLES
                and verify_password(payload.password, staff_pg[1])
            ):
                token = create_signed_token(
                    subject_id=staff_pg[0],
                    email=email,
                    full_name=email.split("@")[0],
                    role=staff_pg[2],
                    ttl_seconds=60 * 60 * 24,
                )
                _set_admin_cookie(response, token, request)
                await create_pg_auth_session(
                    db_session,
                    user_id=uuid.UUID(staff_pg[0]),
                    token_hash=hash_token(token),
                    role_code=staff_pg[2],
                    ttl_days=1,
                )
                await record_pg_audit(
                    db_session,
                    actor_type="admin",
                    actor_identifier=email,
                    action_code="STAFF_LOGIN",
                    detail_summary=f"Role={staff_pg[2]}",
                )
                await db_session.commit()
                return {
                    "admin": {
                        "email": email,
                        "name": email.split("@")[0],
                        "role": staff_pg[2],
                    },
                    "access_token": token,
                }
            await record_pg_audit(
                db_session,
                actor_type="system",
                actor_identifier=email,
                action_code="ADMIN_LOGIN_FAILED",
                detail_summary="Rejected admin sign-in attempt",
            )
            await db_session.commit()
        if env_reason == "not_configured":
            raise HTTPException(
                status_code=503,
                detail={
                    "code": "ADMIN_NOT_CONFIGURED",
                    "message": "Admin credentials are not configured on the server.",
                },
            )
        raise HTTPException(
            status_code=401,
            detail={
                "code": "INVALID_ADMIN_CREDENTIALS",
                "message": "Incorrect administrator email or password.",
            },
        )

    staff = repo.execute_one("SELECT * FROM users WHERE email = ? AND is_active = 1", (email,))
    if (
        staff
        and staff["role_code"] in ADMIN_ROLES
        and verify_password(payload.password, staff["password_hash"])
    ):
        token = create_signed_token(
            subject_id=staff["user_id"],
            email=staff["email"],
            full_name=staff["full_name"],
            role=staff["role_code"],
            ttl_seconds=60 * 60 * 24,
        )
        _set_admin_cookie(response, token, request)
        repo.record_audit(
            actor_type="admin",
            actor_email=staff["email"],
            action="STAFF_LOGIN",
            detail=f"Role={staff['role_code']}",
        )
        return {
            "admin": {
                "email": staff["email"],
                "name": staff["full_name"],
                "role": staff["role_code"],
            },
            "access_token": token,
        }

    repo.record_audit(
        actor_type="system",
        actor_email=email,
        action="ADMIN_LOGIN_FAILED",
        detail="Rejected admin sign-in attempt",
    )
    if env_reason == "not_configured":
        raise HTTPException(
            status_code=503,
            detail={
                "code": "ADMIN_NOT_CONFIGURED",
                "message": "Admin credentials are not configured on the server.",
            },
        )
    raise HTTPException(
        status_code=401,
        detail={
            "code": "INVALID_ADMIN_CREDENTIALS",
            "message": "Incorrect administrator email or password.",
        },
    )


@admin_router.post("/auth/logout")
async def admin_logout(
    request: Request,
    response: Response,
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, bool]:
    """Sign out of the admin session, revoking DB-backed staff sessions when configured."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    raw_token = _extract_token(request, "theervu_admin_session")
    try:
        claims = await get_current_admin_claims(request)
        if session_factory is not None:
            async with session_factory() as db_session:
                if raw_token:
                    await revoke_pg_auth_session(db_session, token_hash=hash_token(raw_token))
                await record_pg_audit(
                    db_session,
                    actor_type="admin",
                    actor_identifier=claims.email,
                    action_code="ADMIN_LOGOUT",
                    detail_summary="Signed out of admin console",
                )
                await db_session.commit()
        else:
            repo.record_audit(
                actor_type="admin",
                actor_email=claims.email,
                action="ADMIN_LOGOUT",
                detail="Signed out of admin console",
            )
    except HTTPException:
        pass
    response.delete_cookie("theervu_admin_session", path="/")
    return {"ok": True}


@admin_router.get("/auth/me")
def admin_me(
    claims: SessionClaims = Depends(get_current_admin_claims),  # noqa: B008
) -> dict[str, Any]:
    """Return current admin principal and role."""

    return {"admin": {"email": claims.email, "name": claims.full_name, "role": claims.role}}


@admin_router.get("/overview")
async def admin_overview(
    request: Request,
    claims: SessionClaims = Depends(require_admin_permission("admin:overview")),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Return real operational metrics across users, cases, sources, rules, and audits."""

    _ = claims
    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            overview = await get_pg_admin_overview(db_session)
            overview["recent_cases"] = (await list_pg_admin_cases(db_session))[:6]
            overview["recent_audit_logs"] = await list_pg_audit_logs(db_session, limit=8)
            return overview
    users_cnt = repo.execute_one("SELECT COUNT(*) AS cnt FROM users WHERE role_code = 'user'")
    total_cases = repo.execute_one("SELECT COUNT(*) AS cnt FROM cases")
    resolved_cases = repo.execute_one(
        "SELECT COUNT(*) AS cnt FROM cases WHERE status IN ('resolved', 'closed')"
    )
    pending_reviews = repo.execute_one(
        "SELECT COUNT(*) AS cnt FROM reviews WHERE status = 'pending'"
    )
    recent_cases = repo.execute_query("SELECT * FROM cases ORDER BY updated_at DESC LIMIT 6")
    recent_audits = repo.execute_query("SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT 8")
    total_c = int(total_cases["cnt"]) if total_cases else 0
    resolved_c = int(resolved_cases["cnt"]) if resolved_cases else 0
    return {
        "metrics": {
            "total_users": int(users_cnt["cnt"]) if users_cnt else 0,
            "total_cases": total_c,
            "open_cases": max(0, total_c - resolved_c),
            "resolved_cases": resolved_c,
            "pending_reviews": int(pending_reviews["cnt"]) if pending_reviews else 0,
        },
        "recent_cases": recent_cases,
        "recent_audit_logs": recent_audits,
    }


@admin_router.get("/users")
async def admin_list_users(
    request: Request,
    claims: SessionClaims = Depends(require_admin_permission("admin:users:read")),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """List sanitised user accounts (never exposing password hashes)."""

    _ = claims
    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            return {"users": await list_pg_admin_users(db_session)}
    rows = repo.execute_query(
        """
        SELECT u.user_id, u.full_name, u.email, u.preferred_locale, u.role_code, u.created_at,
               (SELECT COUNT(*) FROM cases c WHERE c.owner_user_id = u.user_id) AS case_count
        FROM users u
        ORDER BY u.created_at DESC
        """
    )
    return {"users": rows}


@admin_router.get("/cases")
async def admin_list_cases(
    request: Request,
    claims: SessionClaims = Depends(require_admin_permission("admin:cases:read")),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """List cases for authorised staff oversight (excluding raw evidence bytes)."""

    _ = claims
    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            return {"cases": await list_pg_admin_cases(db_session)}
    rows = repo.execute_query(
        """
        SELECT case_id, case_reference, user_email, title, category_label,
               status, created_at, updated_at
        FROM cases ORDER BY updated_at DESC
        """
    )
    return {"cases": rows}


@admin_router.patch("/cases")
async def admin_update_case_status(
    payload: AdminCaseStatusRequest,
    request: Request,
    claims: SessionClaims = Depends(require_admin_permission("admin:cases:status")),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Update case status with audit logging and user notification."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            row = (
                await db_session.execute(
                    select(CaseRecord, CaseIntakeDetail)
                    .join(CaseIntakeDetail, CaseRecord.case_id == CaseIntakeDetail.case_id)
                    .where(CaseIntakeDetail.case_reference == payload.case_id)
                )
            ).first()
            if row is None:
                raise HTTPException(status_code=404)
            rec, intake = row[0], row[1]
            rec.status = payload.status
            if rec.owner_user_id is not None:
                await create_user_notification(
                    db_session,
                    user_id=rec.owner_user_id,
                    kind="case",
                    title="Case status updated",
                    message=f"{intake.case_reference} status updated to {payload.status}.",
                    href=f"/app/cases/{intake.case_reference}",
                )
            await record_pg_audit(
                db_session,
                actor_type="admin",
                actor_identifier=claims.email,
                action_code="CASE_STATUS_UPDATED",
                detail_summary=f"{intake.case_reference} -> {payload.status}",
            )
            await db_session.commit()
            return {"ok": True, "case_id": intake.case_reference, "status": rec.status}

    row = repo.execute_one(
        "SELECT * FROM cases WHERE case_id = ? OR case_reference = ?",
        (payload.case_id, payload.case_id),
    )
    if not row:
        raise HTTPException(status_code=404)

    now = utc_now_iso()
    repo.execute_write(
        "UPDATE cases SET status = ?, updated_at = ? WHERE case_id = ?",
        (payload.status, now, row["case_id"]),
    )
    repo.record_audit(
        actor_type="admin",
        actor_email=claims.email,
        action="CASE_STATUS_UPDATED",
        detail=f"{row['case_reference']}: {row['status']} -> {payload.status}",
    )
    if row["owner_user_id"]:
        repo.create_notification(
            user_id=row["owner_user_id"],
            kind="case",
            title="Case status updated",
            message=f"{row['case_reference']} updated to {payload.status.replace('_', ' ')}.",
            href=f"/app/cases/{row['case_reference']}",
        )
    updated = repo.execute_one("SELECT * FROM cases WHERE case_id = ?", (row["case_id"],))
    return {"case": updated}


@admin_router.get("/categories")
async def admin_list_categories(
    request: Request,
    claims: SessionClaims = Depends(require_admin_permission("admin:overview")),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    _ = claims
    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            return {"categories": await list_pg_categories(db_session)}
    return {"categories": repo.execute_query("SELECT * FROM categories ORDER BY updated_at DESC")}


@admin_router.post("/categories", status_code=201)
async def admin_create_category(
    payload: CategoryCreateRequest,
    request: Request,
    claims: SessionClaims = Depends(require_admin_permission("admin:categories:manage")),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        code = payload.name_en.lower().strip().replace(" ", "_")[:60]
        async with session_factory() as db_session:
            cat = IssueCategory(
                issue_category_id=uuid.uuid4(),
                jurisdiction_code="IN-TN",
                category_code=code,
                category_name_en=payload.name_en.strip(),
                category_name_ta=payload.name_ta.strip() or payload.name_en.strip(),
                is_active=True,
            )
            db_session.add(cat)
            await record_pg_audit(
                db_session,
                actor_type="admin",
                actor_identifier=claims.email,
                action_code="CATEGORY_CREATED",
                detail_summary=code,
            )
            await db_session.commit()
            return {
                "category": {
                    "id": str(cat.issue_category_id),
                    "category_code": cat.category_code,
                    "name_en": cat.category_name_en,
                    "name_ta": cat.category_name_ta,
                    "active": cat.is_active,
                }
            }
    cid = str(uuid.uuid4())
    code = payload.name_en.strip().lower().replace(" ", "_")[:60]
    now = utc_now_iso()
    repo.execute_write(
        """
        INSERT INTO categories (
            category_id, category_code, name_en, name_ta, description, is_active, updated_at
        )
        VALUES (?, ?, ?, ?, ?, 1, ?)
        """,
        (
            cid,
            f"{code}_{uuid.uuid4().hex[:4]}",
            payload.name_en.strip(),
            payload.name_ta.strip() or payload.name_en.strip(),
            payload.description.strip(),
            now,
        ),
    )
    repo.record_audit(
        actor_type="admin",
        actor_email=claims.email,
        action="CATEGORY_ADDED",
        detail=payload.name_en.strip(),
    )
    return {"category": repo.execute_one("SELECT * FROM categories WHERE category_id = ?", (cid,))}


@admin_router.patch("/categories")
async def admin_toggle_category(
    payload: CategoryPatchRequest,
    request: Request,
    claims: SessionClaims = Depends(require_admin_permission("admin:categories:manage")),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        try:
            cat_uuid = uuid.UUID(payload.id)
        except ValueError as exc:
            raise HTTPException(status_code=404) from exc
        async with session_factory() as db_session:
            cat = (
                await db_session.execute(
                    select(IssueCategory).where(IssueCategory.issue_category_id == cat_uuid)
                )
            ).scalar_one_or_none()
            if cat is None:
                raise HTTPException(status_code=404)
            cat.is_active = payload.active
            await db_session.commit()
            return {"ok": True, "id": payload.id, "active": payload.active}
    updated = repo.execute_write(
        "UPDATE categories SET is_active = ?, updated_at = ? WHERE category_id = ?",
        (1 if payload.active else 0, utc_now_iso(), payload.id),
    )
    if not updated:
        raise HTTPException(status_code=404)
    repo.record_audit(
        actor_type="admin",
        actor_email=claims.email,
        action="CATEGORY_UPDATED",
        detail=f"{payload.id} -> {payload.active}",
    )
    return {
        "category": repo.execute_one(
            "SELECT * FROM categories WHERE category_id = ?", (payload.id,)
        )
    }


@admin_router.get("/knowledge-sources")
async def admin_list_sources(
    request: Request,
    claims: SessionClaims = Depends(require_admin_permission("admin:overview")),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    _ = claims
    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            return {"sources": await list_pg_knowledge_sources(db_session)}
    return {
        "knowledge_sources": repo.execute_query(
            "SELECT * FROM knowledge_sources ORDER BY updated_at DESC"
        )
    }


@admin_router.post("/knowledge-sources", status_code=201)
async def admin_create_source(
    payload: KnowledgeCreateRequest,
    request: Request,
    claims: SessionClaims = Depends(require_admin_permission("admin:knowledge:manage")),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            src = await create_pg_knowledge_source(
                db_session,
                title=payload.title.strip(),
                publisher=payload.publisher.strip(),
                official_url=payload.official_url.strip(),
                jurisdiction_code=payload.jurisdiction_code.strip(),
                category_code=payload.category_code.strip(),
                excerpt_en=payload.excerpt_en,
                actor_email=claims.email,
            )
            return {
                "source": {
                    "id": str(src.knowledge_source_id),
                    "title": src.source_title,
                    "status": src.status,
                    "official_url": src.source_url,
                }
            }
    sid = str(uuid.uuid4())
    skey = f"src-{uuid.uuid4().hex[:8]}"
    now = utc_now_iso()
    repo.execute_write(
        """
        INSERT INTO knowledge_sources (
            source_id, source_key, title, publisher, official_url, jurisdiction_code,
            category_code, version_label, status, reviewer_actor, effective_date,
            last_checked_at, review_by_date, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, 'v1.0', 'draft', NULL, ?, ?, ?, ?, ?)
        """,
        (
            sid,
            skey,
            payload.title.strip(),
            payload.publisher.strip(),
            payload.official_url.strip(),
            payload.jurisdiction_code.strip(),
            payload.category_code.strip(),
            now[:10],
            now,
            utc_future_iso(days=180)[:10],
            now,
            now,
        ),
    )
    if payload.excerpt_en.strip():
        repo.execute_write(
            """
            INSERT INTO knowledge_chunks (
                chunk_id, source_id, category_code, jurisdiction_code, locale,
                excerpt_text, keywords_text, created_at
            ) VALUES (?, ?, ?, ?, 'en', ?, ?, ?)
            """,
            (
                str(uuid.uuid4()),
                sid,
                payload.category_code.strip(),
                payload.jurisdiction_code.strip(),
                payload.excerpt_en.strip(),
                payload.title.strip(),
                now,
            ),
        )
    repo.record_audit(
        actor_type="admin",
        actor_email=claims.email,
        action="KNOWLEDGE_SOURCE_ADDED",
        detail=payload.title.strip(),
    )
    return {
        "knowledge_source": repo.execute_one(
            "SELECT * FROM knowledge_sources WHERE source_id = ?", (sid,)
        )
    }


@admin_router.patch("/knowledge-sources")
async def admin_update_source_status(
    payload: KnowledgeStatusRequest,
    request: Request,
    claims: SessionClaims = Depends(require_admin_permission("admin:knowledge:manage")),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        if payload.status in {"approved", "published"}:
            require_admin_permission("admin:knowledge:approve")(claims)
        try:
            src_uuid = uuid.UUID(payload.id)
        except ValueError as exc:
            raise HTTPException(status_code=404) from exc
        async with session_factory() as db_session:
            updated_src = await update_pg_knowledge_source_status(
                db_session,
                source_id=src_uuid,
                new_status=payload.status,
                actor_email=claims.email,
            )
            if updated_src is None:
                raise HTTPException(status_code=404)
            return {"ok": True, "id": payload.id, "status": updated_src.status}
    if payload.status in {"approved", "published"} and claims.role not in {
        "super_admin",
        "knowledge_reviewer",
    }:
        raise HTTPException(status_code=403)
    now = utc_now_iso()
    updated = repo.execute_write(
        """
        UPDATE knowledge_sources
        SET status = ?, reviewer_actor = ?, last_checked_at = ?, updated_at = ?
        WHERE source_id = ?
        """,
        (payload.status, claims.email, now, now, payload.id),
    )
    if not updated:
        raise HTTPException(status_code=404)
    repo.record_audit(
        actor_type="admin",
        actor_email=claims.email,
        action="KNOWLEDGE_SOURCE_UPDATED",
        detail=f"{payload.id} -> {payload.status}",
    )
    return {
        "knowledge_source": repo.execute_one(
            "SELECT * FROM knowledge_sources WHERE source_id = ?", (payload.id,)
        )
    }


@admin_router.get("/resolution-rules")
async def admin_list_rules(
    request: Request,
    claims: SessionClaims = Depends(require_admin_permission("admin:overview")),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    _ = claims
    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            return {"rules": await list_pg_resolution_rules(db_session)}
    return {
        "resolution_rules": repo.execute_query(
            "SELECT * FROM resolution_rules ORDER BY updated_at DESC"
        )
    }


@admin_router.post("/resolution-rules", status_code=201)
async def admin_create_rule(
    payload: RuleCreateRequest,
    request: Request,
    claims: SessionClaims = Depends(require_admin_permission("admin:rules:manage")),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            rule = await create_pg_resolution_rule(
                db_session,
                title=payload.title.strip(),
                category_code=payload.category_code.strip(),
                version_number=payload.version_number,
                route_name=payload.route_name.strip(),
                official_url=payload.official_url.strip(),
                actor_email=claims.email,
            )
            return {
                "rule": {
                    "id": str(rule.knowledge_rule_id),
                    "rule_key": rule.rule_key,
                    "status": rule.status,
                }
            }
    rid = str(uuid.uuid4())
    rkey = f"rule-{uuid.uuid4().hex[:8]}"
    defn = {
        "required_facts": ["seller_or_brand"],
        "recommended_evidence": ["Purchase receipt or payment proof"],
        "route_name": payload.route_name.strip(),
        "official_url": payload.official_url.strip(),
        "next_steps": ["Verify confirmed facts before contacting the official channel."],
    }
    repo.execute_write(
        """
        INSERT INTO resolution_rules (
            rule_id, rule_key, category_code, title, version_number,
            status, definition_json, updated_at
        ) VALUES (?, ?, ?, ?, ?, 'draft', ?, ?)
        """,
        (
            rid,
            rkey,
            payload.category_code.strip(),
            payload.title.strip(),
            payload.version_number,
            json.dumps(defn),
            utc_now_iso(),
        ),
    )
    repo.record_audit(
        actor_type="admin",
        actor_email=claims.email,
        action="RULE_ADDED",
        detail=payload.title.strip(),
    )
    return {
        "resolution_rule": repo.execute_one(
            "SELECT * FROM resolution_rules WHERE rule_id = ?", (rid,)
        )
    }


@admin_router.patch("/resolution-rules")
async def admin_update_rule_status(
    payload: RuleStatusRequest,
    request: Request,
    claims: SessionClaims = Depends(require_admin_permission("admin:rules:manage")),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        if payload.status in {"approved", "published"}:
            require_admin_permission("admin:rules:approve")(claims)
        try:
            rule_uuid = uuid.UUID(payload.id)
        except ValueError as exc:
            raise HTTPException(status_code=404) from exc
        async with session_factory() as db_session:
            rule = (
                await db_session.execute(
                    select(KnowledgeRule).where(KnowledgeRule.knowledge_rule_id == rule_uuid)
                )
            ).scalar_one_or_none()
            if rule is None:
                raise HTTPException(status_code=404)
            rule.status = payload.status
            await record_pg_audit(
                db_session,
                actor_type="admin",
                actor_identifier=claims.email,
                action_code="RESOLUTION_RULE_STATUS_UPDATED",
                detail_summary=f"{payload.id} -> {payload.status}",
            )
            await db_session.commit()
            return {"ok": True, "id": payload.id, "status": rule.status}
    if payload.status in {"approved", "published"} and claims.role not in {
        "super_admin",
        "knowledge_reviewer",
    }:
        raise HTTPException(status_code=403)
    updated = repo.execute_write(
        "UPDATE resolution_rules SET status = ?, updated_at = ? WHERE rule_id = ?",
        (payload.status, utc_now_iso(), payload.id),
    )
    if not updated:
        raise HTTPException(status_code=404)
    repo.record_audit(
        actor_type="admin",
        actor_email=claims.email,
        action="RULE_UPDATED",
        detail=f"{payload.id} -> {payload.status}",
    )
    return {
        "resolution_rule": repo.execute_one(
            "SELECT * FROM resolution_rules WHERE rule_id = ?", (payload.id,)
        )
    }


@admin_router.get("/content")
async def admin_get_content(
    request: Request,
    claims: SessionClaims = Depends(require_admin_permission("admin:overview")),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    _ = claims
    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            rows = (
                await db_session.execute(
                    select(UserFeedback).order_by(UserFeedback.created_at.desc()).limit(200)
                )
            ).scalars().all()
            return {
                "reviews": [
                    {
                        "id": str(r.user_feedback_id),
                        "display_name": r.display_name,
                        "context": r.context_label,
                        "quote": r.quote_text,
                        "rating": r.rating,
                        "status": r.moderation_status,
                        "created_at": r.created_at.isoformat(),
                    }
                    for r in rows
                ]
            }
    reviews = repo.execute_query("SELECT * FROM reviews ORDER BY created_at DESC")
    return {"reviews": reviews}


@admin_router.patch("/content")
async def admin_moderate_review(
    payload: ReviewPatchRequest,
    request: Request,
    claims: SessionClaims = Depends(require_admin_permission("admin:reviews:moderate")),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        try:
            fb_uuid = uuid.UUID(payload.id)
        except ValueError as exc:
            raise HTTPException(status_code=404) from exc
        async with session_factory() as db_session:
            fb = (
                await db_session.execute(
                    select(UserFeedback).where(UserFeedback.user_feedback_id == fb_uuid)
                )
            ).scalar_one_or_none()
            if fb is None:
                raise HTTPException(status_code=404)
            fb.moderation_status = payload.status
            await record_pg_audit(
                db_session,
                actor_type="admin",
                actor_identifier=claims.email,
                action_code="REVIEW_MODERATED",
                detail_summary=f"{payload.id} -> {payload.status}",
            )
            await db_session.commit()
            await db_session.refresh(fb)
            return {
                "review": {
                    "id": str(fb.user_feedback_id),
                    "display_name": fb.display_name,
                    "context": fb.context_label,
                    "quote": fb.quote_text,
                    "rating": fb.rating,
                    "status": fb.moderation_status,
                    "created_at": fb.created_at.isoformat(),
                }
            }
    updated = repo.execute_write(
        "UPDATE reviews SET status = ? WHERE review_id = ?",
        (payload.status, payload.id),
    )
    if not updated:
        raise HTTPException(status_code=404)
    repo.record_audit(
        actor_type="admin",
        actor_email=claims.email,
        action="REVIEW_MODERATED",
        detail=f"{payload.id} -> {payload.status}",
    )
    return {"review": repo.execute_one("SELECT * FROM reviews WHERE review_id = ?", (payload.id,))}


@admin_router.get("/audit-logs")
async def admin_audit_logs(
    request: Request,
    claims: SessionClaims = Depends(require_admin_permission("admin:audit:read")),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    _ = claims
    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            return {"logs": await list_pg_audit_logs(db_session)}
    return {
        "audit_logs": repo.execute_query(
            "SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT 200"
        )
    }


@admin_router.get("/settings")
async def admin_get_settings(
    request: Request,
    claims: SessionClaims = Depends(require_admin_permission("admin:overview")),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    _ = claims
    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            return {"settings": await get_pg_site_settings(db_session)}
    row = repo.execute_one(
        "SELECT setting_value, updated_at FROM system_settings WHERE setting_key = 'site'"
    )
    settings_val = json.loads(row["setting_value"]) if row else {}
    return {"settings": settings_val}


@admin_router.patch("/settings")
async def admin_update_settings(
    payload: SettingsPatchRequest,
    request: Request,
    claims: SessionClaims = Depends(require_admin_permission("admin:settings:manage")),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            updated = await upsert_pg_site_settings(
                db_session,
                values=payload.model_dump(),
                actor_email=claims.email,
            )
            return {"settings": updated}
    now = utc_now_iso()
    value = payload.model_dump()
    repo.execute_write(
        "UPDATE system_settings SET setting_value = ?, updated_at = ? WHERE setting_key = 'site'",
        (json.dumps(value), now),
    )
    repo.record_audit(
        actor_type="admin",
        actor_email=claims.email,
        action="SETTINGS_UPDATED",
        detail=f"default_language={payload.default_language}",
    )
    return {"settings": value}


@admin_router.post("/staff", status_code=201)
async def admin_create_staff(
    payload: StaffCreateRequest,
    request: Request,
    claims: SessionClaims = Depends(require_admin_permission("admin:staff:manage")),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Create a least-privilege staff account (never super_admin via API)."""

    try:
        email = validate_email(payload.email)
        validate_password_strength(payload.password)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={"code": "VALIDATION_ERROR", "message": str(exc)},
        ) from exc

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            if await get_user_by_email(db_session, email) is not None:
                raise HTTPException(status_code=409)
            role_obj = (
                await db_session.execute(
                    select(IdentityRole).where(IdentityRole.role_code == payload.role_code)
                )
            ).scalar_one_or_none()
            if role_obj is None:
                role_obj = IdentityRole(
                    role_id=uuid.uuid4(),
                    role_code=payload.role_code,
                    role_name=payload.role_code.replace("_", " ").title(),
                )
                db_session.add(role_obj)
                await db_session.flush()
            user_uuid = uuid.uuid4()
            db_session.add(
                IdentityUser(
                    user_id=user_uuid,
                    auth_subject=f"staff:{user_uuid}",
                    preferred_locale="en",
                )
            )
            db_session.add(
                IdentityUserProfile(
                    user_profile_id=uuid.uuid4(),
                    user_id=user_uuid,
                    email=email,
                    full_name=payload.full_name.strip(),
                    password_hash=hash_password(payload.password),
                    is_active=True,
                    notification_preferences={},
                )
            )
            db_session.add(
                IdentityUserRole(
                    user_role_id=uuid.uuid4(),
                    user_id=user_uuid,
                    role_id=role_obj.role_id,
                )
            )
            await record_pg_audit(
                db_session,
                actor_type="admin",
                actor_identifier=claims.email,
                action_code="STAFF_CREATED",
                detail_summary=f"{email} ({payload.role_code})",
            )
            await db_session.commit()
            return {
                "staff": {
                    "id": str(user_uuid),
                    "email": email,
                    "full_name": payload.full_name.strip(),
                    "role": payload.role_code,
                }
            }

    if repo.execute_one("SELECT user_id FROM users WHERE email = ?", (email,)):
        raise HTTPException(status_code=409)

    uid = str(uuid.uuid4())
    now = utc_now_iso()
    repo.execute_write(
        """
        INSERT INTO users (
            user_id, email, full_name, password_hash, preferred_locale, role_code,
            is_active, notification_preferences, created_at, updated_at
        ) VALUES (?, ?, ?, ?, 'en', ?, 1, '{}', ?, ?)
        """,
        (
            uid,
            email,
            payload.full_name.strip(),
            hash_password(payload.password),
            payload.role_code,
            now,
            now,
        ),
    )
    repo.record_audit(
        actor_type="admin",
        actor_email=claims.email,
        action="STAFF_CREATED",
        detail=f"{email} ({payload.role_code})",
    )
    return {
        "staff": {
            "id": uid,
            "email": email,
            "full_name": payload.full_name.strip(),
            "role": payload.role_code,
        }
    }
