"""Owner-scoped case management, intake details, timeline, and status transitions."""

from __future__ import annotations

import json
import secrets
import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from theervu.api.dependencies.auth_dependencies import (
    get_current_actor_claims,
    get_repository,
)
from theervu.core.local_repository import LocalRelationalRepository, utc_now_iso
from theervu.core.security import SessionClaims
from theervu.modules.cases.cases_repository import (
    assert_pg_case_owner,
    create_pg_case,
    format_pg_case,
    list_pg_case_events,
    list_pg_cases,
)
from theervu.modules.cases.models import CaseEvent, CaseStatusHistory
from theervu.modules.classification.classifier import classify_problem
from theervu.modules.identity.auth_repository import record_pg_audit
from theervu.modules.operations.notifications_repository import create_user_notification

cases_router = APIRouter(prefix="/cases", tags=["Cases"])

ALLOWED_CASE_STATUSES = {
    "draft",
    "submitted",
    "in_review",
    "needs_info",
    "guidance_ready",
    "prepared",
    "resolved",
    "closed",
}


class CreateCaseRequest(BaseModel):
    title: str = Field(min_length=4, max_length=120)
    category: str = Field(min_length=2, max_length=80)
    description: str = Field(min_length=15, max_length=3000)
    locale: str = Field(default="en", pattern="^(en|ta)$")
    seller_or_brand: str = Field(default="", max_length=120)
    order_reference: str = Field(default="", max_length=80)
    incident_date: str = Field(default="", max_length=30)
    amount: str = Field(default="", max_length=40)
    expected_outcome: str = Field(default="", max_length=400)
    status: str = Field(default="submitted", pattern="^(draft|submitted)$")


class UpdateCaseRequest(BaseModel):
    title: str | None = Field(default=None, min_length=4, max_length=120)
    category: str | None = Field(default=None, min_length=2, max_length=80)
    description: str | None = Field(default=None, min_length=15, max_length=3000)
    seller_or_brand: str | None = Field(default=None, max_length=120)
    order_reference: str | None = Field(default=None, max_length=80)
    incident_date: str | None = Field(default=None, max_length=30)
    amount: str | None = Field(default=None, max_length=40)
    expected_outcome: str | None = Field(default=None, max_length=400)
    status: str | None = None


class CreateEventRequest(BaseModel):
    event_type: str = Field(min_length=2, max_length=60)
    note: str = Field(min_length=2, max_length=400)


def assert_case_owner(
    repo: LocalRelationalRepository, case_id_or_ref: str, claims: SessionClaims
) -> dict[str, Any]:
    """Load a case and verify ownership strictly on the server."""

    row = repo.execute_one(
        "SELECT * FROM cases WHERE case_id = ? OR case_reference = ?",
        (case_id_or_ref, case_id_or_ref),
    )
    if not row:
        raise HTTPException(status_code=404)
    if claims.role == "user" and row["owner_user_id"] == claims.subject_id:
        return row
    if claims.role == "guest" and row["guest_session_id"] == claims.subject_id:
        return row
    raise HTTPException(status_code=404)


def _record_case_event(
    repo: LocalRelationalRepository,
    *,
    case_id: str,
    actor: str,
    event_type: str,
    metadata: dict[str, Any],
) -> None:
    repo.execute_write(
        """
        INSERT INTO case_events (
            case_event_id, case_id, actor, event_type, metadata_json, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (str(uuid.uuid4()), case_id, actor, event_type, json.dumps(metadata), utc_now_iso()),
    )


def _format_case(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["case_reference"],
        "case_id": row["case_id"],
        "case_reference": row["case_reference"],
        "title": row["title"],
        "category": row["category_label"],
        "category_code": row["category_code"],
        "locale": row["locale"],
        "jurisdiction_code": row["jurisdiction_code"],
        "description": row["description"],
        "seller_or_brand": row["seller_or_brand"],
        "order_reference": row["order_reference"],
        "incident_date": row["incident_date"],
        "amount": row["amount"],
        "expected_outcome": row["expected_outcome"],
        "status": row["status"],
        "classification_confidence": row["classification_confidence"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


@cases_router.get("")
async def list_cases(
    request: Request,
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    claims: SessionClaims = Depends(get_current_actor_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """List cases belonging solely to the authenticated user or guest."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            items = await list_pg_cases(db_session, claims=claims, limit=limit, offset=offset)
        return {"cases": items}

    col = "owner_user_id" if claims.role == "user" else "guest_session_id"
    rows = repo.execute_query(
        f"""
        SELECT * FROM cases
        WHERE {col} = ?
        ORDER BY updated_at DESC
        LIMIT ? OFFSET ?
        """,
        (claims.subject_id, limit, offset),
    )
    return {"cases": [_format_case(r) for r in rows]}


@cases_router.post("", status_code=201)
async def create_case(
    payload: CreateCaseRequest,
    request: Request,
    claims: SessionClaims = Depends(get_current_actor_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Create a case, classify it, and persist initial facts."""

    classified = classify_problem(
        description=payload.description,
        selected_category_label=payload.category,
        locale=payload.locale,
    )
    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            record, intake = await create_pg_case(
                db_session,
                claims=claims,
                title=payload.title.strip(),
                category_code=classified.category_code,
                category_label=payload.category.strip(),
                description=payload.description.strip(),
                locale=payload.locale,
                seller_or_brand=payload.seller_or_brand.strip(),
                order_reference=payload.order_reference.strip(),
                incident_date=payload.incident_date.strip(),
                amount=payload.amount.strip(),
                expected_outcome=payload.expected_outcome.strip(),
                status=payload.status,
                classification_confidence=classified.confidence,
            )
            if claims.role == "user":
                await create_user_notification(
                    db_session,
                    user_id=uuid.UUID(claims.subject_id),
                    kind="case",
                    title="Draft case saved" if payload.status == "draft" else "New case saved",
                    message=(
                        f'{intake.case_reference} — "{payload.title.strip()}" '
                        "is ready in your workspace."
                    ),
                    href=f"/app/cases/{intake.case_reference}",
                )
            await record_pg_audit(
                db_session,
                actor_type=claims.role,
                actor_identifier=claims.email,
                action_code="CASE_CREATED",
                detail_summary=f"{intake.case_reference} ({classified.category_code})",
            )
            await db_session.commit()
            return {"case": format_pg_case(record, intake, payload.seller_or_brand.strip())}

    case_uuid = str(uuid.uuid4())
    case_ref = f"THV-{datetime.now().year}-{secrets.token_hex(3).upper()}"
    now = utc_now_iso()

    owner_user = claims.subject_id if claims.role == "user" else None
    guest_id = claims.subject_id if claims.role == "guest" else None

    repo.execute_write(
        """
        INSERT INTO cases (
            case_id, case_reference, owner_user_id, guest_session_id, user_email,
            title, category_code, category_label, locale, jurisdiction_code,
            description, seller_or_brand, order_reference, incident_date, amount,
            expected_outcome, status, classification_confidence, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'IN-TN', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            case_uuid,
            case_ref,
            owner_user,
            guest_id,
            claims.email if claims.role == "user" else "",
            payload.title.strip(),
            classified.category_code,
            payload.category.strip(),
            payload.locale,
            payload.description.strip(),
            payload.seller_or_brand.strip(),
            payload.order_reference.strip(),
            payload.incident_date.strip(),
            payload.amount.strip(),
            payload.expected_outcome.strip(),
            payload.status,
            classified.confidence,
            now,
            now,
        ),
    )

    # Seed user-supplied fields as confirmed intake facts (separate from OCR candidates).
    for ftype, fval in (
        ("seller_or_brand", payload.seller_or_brand.strip()),
        ("order_reference", payload.order_reference.strip()),
        ("incident_date", payload.incident_date.strip()),
        ("amount", payload.amount.strip()),
        ("expected_outcome", payload.expected_outcome.strip()),
    ):
        if fval:
            repo.execute_write(
                """
                INSERT INTO extracted_facts (
                    fact_id, case_id, evidence_file_id, fact_type, candidate_value,
                    confirmed_value, status, source_page_number, confidence, confirmed_at,
                    created_at, updated_at
                ) VALUES (?, ?, NULL, ?, ?, ?, 'confirmed', NULL, 1.0, ?, ?, ?)
                """,
                (str(uuid.uuid4()), case_uuid, ftype, fval, fval, now, now, now),
            )

    _record_case_event(
        repo,
        case_id=case_uuid,
        actor=claims.email,
        event_type="CASE_CREATED",
        metadata={"status": payload.status, "category_code": classified.category_code},
    )
    if claims.role == "user":
        repo.create_notification(
            user_id=claims.subject_id,
            kind="case",
            title="Draft case saved" if payload.status == "draft" else "New case saved",
            message=f'{case_ref} — "{payload.title.strip()}" is ready in your workspace.',
            href=f"/app/cases/{case_ref}",
        )
    repo.record_audit(
        actor_type=claims.role,
        actor_email=claims.email,
        action="CASE_CREATED",
        detail=f"{case_ref} ({classified.category_code})",
    )

    created = repo.execute_one("SELECT * FROM cases WHERE case_id = ?", (case_uuid,))
    assert created is not None
    return {"case": _format_case(created)}


@cases_router.get("/{case_id}")
async def get_case(
    case_id: str,
    request: Request,
    claims: SessionClaims = Depends(get_current_actor_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Fetch one owned case with its events, facts, and documents."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            record, intake = await assert_pg_case_owner(db_session, case_id, claims)
            events = await list_pg_case_events(db_session, record.case_id)
            return {"case": format_pg_case(record, intake), "events": events}

    row = assert_case_owner(repo, case_id, claims)
    events = repo.execute_query(
        "SELECT * FROM case_events WHERE case_id = ? ORDER BY created_at DESC",
        (row["case_id"],),
    )
    return {"case": _format_case(row), "events": events}


@cases_router.patch("/{case_id}")
async def update_case(
    case_id: str,
    payload: UpdateCaseRequest,
    request: Request,
    claims: SessionClaims = Depends(get_current_actor_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Update intake details or user-controlled case status."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        if payload.status and payload.status not in ALLOWED_CASE_STATUSES:
            raise HTTPException(
                status_code=400,
                detail={"code": "INVALID_STATUS", "message": "Unsupported case status."},
            )
        async with session_factory() as db_session:
            record, intake = await assert_pg_case_owner(db_session, case_id, claims)
            prev_status = record.status
            meta = dict(intake.guided_answers or {})
            if payload.title:
                intake.title = payload.title.strip()
            if payload.description:
                intake.problem_description = payload.description.strip()
            if payload.category:
                meta["category_label"] = payload.category.strip()
            if payload.seller_or_brand is not None:
                meta["seller_or_brand"] = payload.seller_or_brand.strip()
            if payload.order_reference is not None:
                intake.order_reference = payload.order_reference.strip() or None
            if payload.incident_date is not None:
                meta["incident_date"] = payload.incident_date.strip()
            if payload.amount is not None:
                meta["amount"] = payload.amount.strip()
            if payload.expected_outcome is not None:
                intake.expected_outcome = payload.expected_outcome.strip() or None
            classified = classify_problem(
                description=intake.problem_description,
                selected_category_label=str(meta.get("category_label") or record.category or ""),
                locale=record.locale,
            )
            meta["classification_confidence"] = classified.confidence
            record.category = classified.category_code
            intake.guided_answers = meta
            if payload.status:
                record.status = payload.status
                db_session.add(
                    CaseStatusHistory(
                        case_status_history_id=uuid.uuid4(),
                        case_id=record.case_id,
                        previous_status=prev_status,
                        next_status=payload.status,
                        changed_by_actor=claims.email,
                    )
                )
            db_session.add(
                CaseEvent(
                    case_event_id=uuid.uuid4(),
                    case_id=record.case_id,
                    actor=claims.email,
                    event_type="CASE_UPDATED",
                    safe_metadata={"status": record.status},
                )
            )
            await db_session.commit()
            await db_session.refresh(record)
            await db_session.refresh(intake)
            return {"case": format_pg_case(record, intake)}

    row = assert_case_owner(repo, case_id, claims)
    if payload.status and payload.status not in ALLOWED_CASE_STATUSES:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_STATUS", "message": "Unsupported case status."},
        )

    now = utc_now_iso()
    new_desc = payload.description.strip() if payload.description else row["description"]
    new_cat = payload.category.strip() if payload.category else row["category_label"]
    classified = classify_problem(
        description=new_desc,
        selected_category_label=new_cat,
        locale=row["locale"],
    )

    repo.execute_write(
        """
        UPDATE cases
        SET title = ?, category_code = ?, category_label = ?, description = ?,
            seller_or_brand = ?, order_reference = ?, incident_date = ?, amount = ?,
            expected_outcome = ?, status = ?, classification_confidence = ?, updated_at = ?
        WHERE case_id = ?
        """,
        (
            payload.title.strip() if payload.title else row["title"],
            classified.category_code,
            new_cat,
            new_desc,
            payload.seller_or_brand.strip()
            if payload.seller_or_brand is not None
            else row["seller_or_brand"],
            payload.order_reference.strip()
            if payload.order_reference is not None
            else row["order_reference"],
            payload.incident_date.strip()
            if payload.incident_date is not None
            else row["incident_date"],
            payload.amount.strip() if payload.amount is not None else row["amount"],
            payload.expected_outcome.strip()
            if payload.expected_outcome is not None
            else row["expected_outcome"],
            payload.status or row["status"],
            classified.confidence,
            now,
            row["case_id"],
        ),
    )

    # Keep user-confirmed intake facts synced when updated from guided intake.
    for ftype, fval in (
        ("seller_or_brand", payload.seller_or_brand),
        ("order_reference", payload.order_reference),
        ("incident_date", payload.incident_date),
        ("amount", payload.amount),
        ("expected_outcome", payload.expected_outcome),
    ):
        if fval is not None and fval.strip():
            existing_fact = repo.execute_one(
                """
                SELECT fact_id FROM extracted_facts
                WHERE case_id = ? AND evidence_file_id IS NULL AND fact_type = ?
                """,
                (row["case_id"], ftype),
            )
            cleaned = fval.strip()
            if existing_fact:
                repo.execute_write(
                    """
                    UPDATE extracted_facts
                    SET candidate_value = ?, confirmed_value = ?, status = 'confirmed',
                        confirmed_at = ?, updated_at = ?
                    WHERE fact_id = ?
                    """,
                    (cleaned, cleaned, now, now, existing_fact["fact_id"]),
                )
            else:
                repo.execute_write(
                    """
                    INSERT INTO extracted_facts (
                        fact_id, case_id, evidence_file_id, fact_type, candidate_value,
                        confirmed_value, status, source_page_number, confidence, confirmed_at,
                        created_at, updated_at
                    ) VALUES (?, ?, NULL, ?, ?, ?, 'confirmed', NULL, 1.0, ?, ?, ?)
                    """,
                    (str(uuid.uuid4()), row["case_id"], ftype, cleaned, cleaned, now, now, now),
                )

    _record_case_event(
        repo,
        case_id=row["case_id"],
        actor=claims.email,
        event_type="CASE_UPDATED",
        metadata={"status": payload.status or row["status"]},
    )
    updated = repo.execute_one("SELECT * FROM cases WHERE case_id = ?", (row["case_id"],))
    assert updated is not None
    return {"case": _format_case(updated)}


@cases_router.post("/{case_id}/events", status_code=201)
async def add_case_event(
    case_id: str,
    payload: CreateEventRequest,
    request: Request,
    claims: SessionClaims = Depends(get_current_actor_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Append a user-managed follow-up note or milestone to an owned case."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            record, _ = await assert_pg_case_owner(db_session, case_id, claims)
            event_uuid = uuid.uuid4()
            db_session.add(
                CaseEvent(
                    case_event_id=event_uuid,
                    case_id=record.case_id,
                    actor=claims.email,
                    event_type=payload.event_type.strip(),
                    safe_metadata={"note": payload.note.strip()},
                )
            )
            await db_session.commit()
            return {"ok": True, "case_event_id": str(event_uuid)}

    row = assert_case_owner(repo, case_id, claims)
    event_id = str(uuid.uuid4())
    now = utc_now_iso()
    repo.execute_write(
        """
        INSERT INTO case_events (
            case_event_id, case_id, actor, event_type, metadata_json, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            event_id,
            row["case_id"],
            claims.email,
            payload.event_type.strip(),
            json.dumps({"note": payload.note.strip()}),
            now,
        ),
    )
    return {"ok": True, "case_event_id": event_id}
