"""Async PostgreSQL repository for owner-scoped cases, intake details, and events."""

from __future__ import annotations

import secrets
import uuid
from datetime import UTC, date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from theervu.core.security import SessionClaims
from theervu.modules.cases.models import (
    CaseEvent,
    CaseIntakeDetail,
    CaseParty,
    CaseRecord,
    CaseStatusHistory,
)
from theervu.modules.evidence.models import ExtractedFact


def _parse_iso_date(raw: str) -> date | None:
    cleaned = raw.strip()
    if not cleaned:
        return None
    try:
        return date.fromisoformat(cleaned[:10])
    except ValueError:
        return None


def _parse_amount(raw: str) -> Decimal | None:
    cleaned = raw.replace(",", "").replace("₹", "").replace("Rs.", "").replace("INR", "").strip()
    if not cleaned:
        return None
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def format_pg_case(
    record: CaseRecord,
    intake: CaseIntakeDetail,
    seller_name: str = "",
) -> dict[str, Any]:
    """Map normalized PostgreSQL case rows into the existing /api/v1/cases contract."""

    meta = dict(intake.guided_answers or {})
    return {
        "id": intake.case_reference,
        "case_id": str(record.case_id),
        "case_reference": intake.case_reference,
        "title": intake.title,
        "category": str(meta.get("category_label") or record.category or ""),
        "category_code": str(record.category or ""),
        "locale": record.locale,
        "jurisdiction_code": str(record.jurisdiction or "IN-TN"),
        "description": intake.problem_description,
        "seller_or_brand": seller_name or str(meta.get("seller_or_brand") or ""),
        "order_reference": intake.order_reference or "",
        "incident_date": (
            intake.incident_date.isoformat()
            if intake.incident_date
            else str(meta.get("incident_date") or "")
        ),
        "amount": (
            str(intake.amount_decimal)
            if intake.amount_decimal is not None
            else str(meta.get("amount") or "")
        ),
        "expected_outcome": intake.expected_outcome or "",
        "status": record.status,
        "classification_confidence": float(meta.get("classification_confidence") or 0.0),
        "created_at": record.created_at.isoformat(),
        "updated_at": record.updated_at.isoformat(),
    }


async def assert_pg_case_owner(
    session: AsyncSession,
    case_id_or_ref: str,
    claims: SessionClaims,
) -> tuple[CaseRecord, CaseIntakeDetail]:
    """Load a PostgreSQL case by UUID or case_reference and verify ownership strictly."""

    try:
        maybe_uuid = uuid.UUID(case_id_or_ref)
        cond = or_(
            CaseRecord.case_id == maybe_uuid,
            CaseIntakeDetail.case_reference == case_id_or_ref,
        )
    except ValueError:
        cond = CaseIntakeDetail.case_reference == case_id_or_ref

    stmt = (
        select(CaseRecord, CaseIntakeDetail)
        .join(CaseIntakeDetail, CaseRecord.case_id == CaseIntakeDetail.case_id)
        .where(cond)
    )
    row = (await session.execute(stmt)).first()
    if row is None:
        raise HTTPException(status_code=404)

    record, intake = row[0], row[1]
    if claims.role == "user" and str(record.owner_user_id) == claims.subject_id:
        return record, intake
    if claims.role == "guest" and str(record.guest_session_id) == claims.subject_id:
        return record, intake
    raise HTTPException(status_code=404)


async def list_pg_cases(
    session: AsyncSession,
    *,
    claims: SessionClaims,
    limit: int = 25,
    offset: int = 0,
) -> list[dict[str, Any]]:
    """List cases belonging solely to the authenticated user or guest."""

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
        select(CaseRecord, CaseIntakeDetail)
        .join(CaseIntakeDetail, CaseRecord.case_id == CaseIntakeDetail.case_id)
        .where(owner_filter)
        .order_by(CaseRecord.updated_at.desc())
        .limit(limit)
        .offset(offset)
    )
    rows = (await session.execute(stmt)).all()
    return [format_pg_case(rec, intake) for rec, intake in rows]


async def create_pg_case(
    session: AsyncSession,
    *,
    claims: SessionClaims,
    title: str,
    category_code: str,
    category_label: str,
    description: str,
    locale: str,
    seller_or_brand: str,
    order_reference: str,
    incident_date: str,
    amount: str,
    expected_outcome: str,
    status: str,
    classification_confidence: float,
) -> tuple[CaseRecord, CaseIntakeDetail]:
    """Create CaseRecord, CaseIntakeDetail, optional seller party, facts, and event."""

    case_uuid = uuid.uuid4()
    case_ref = f"THV-{datetime.now(UTC).year}-{secrets.token_hex(3).upper()}"
    actor_uuid = uuid.UUID(claims.subject_id)

    record = CaseRecord(
        case_id=case_uuid,
        owner_user_id=actor_uuid if claims.role == "user" else None,
        guest_session_id=actor_uuid if claims.role == "guest" else None,
        locale=locale,
        jurisdiction="IN-TN",
        category=category_code,
        status=status,
    )
    intake = CaseIntakeDetail(
        case_intake_detail_id=uuid.uuid4(),
        case_id=case_uuid,
        case_reference=case_ref,
        title=title,
        problem_description=description,
        incident_date=_parse_iso_date(incident_date),
        amount_decimal=_parse_amount(amount),
        currency_code="INR",
        order_reference=order_reference or None,
        expected_outcome=expected_outcome or None,
        guided_answers={
            "category_label": category_label,
            "seller_or_brand": seller_or_brand,
            "incident_date": incident_date,
            "amount": amount,
            "classification_confidence": classification_confidence,
        },
    )
    session.add(record)
    await session.flush()
    session.add(intake)
    await session.flush()

    if seller_or_brand:
        session.add(
            CaseParty(
                case_party_id=uuid.uuid4(),
                case_id=case_uuid,
                party_type="seller_or_provider",
                display_name=seller_or_brand,
            )
        )

    now = datetime.now(UTC)
    for ftype, fval in (
        ("seller_or_brand", seller_or_brand),
        ("order_reference", order_reference),
        ("incident_date", incident_date),
        ("amount", amount),
        ("expected_outcome", expected_outcome),
    ):
        if fval:
            session.add(
                ExtractedFact(
                    extracted_fact_id=uuid.uuid4(),
                    case_id=case_uuid,
                    evidence_file_id=None,
                    fact_type=ftype,
                    candidate_value=fval,
                    confirmed_value=fval,
                    status="confirmed",
                    source_page_number=None,
                    source_region={"source": "user_intake"},
                    confirmed_at=now,
                )
            )

    session.add(
        CaseEvent(
            case_event_id=uuid.uuid4(),
            case_id=case_uuid,
            actor=claims.email,
            event_type="CASE_CREATED",
            safe_metadata={"status": status, "category_code": category_code},
        )
    )
    session.add(
        CaseStatusHistory(
            case_status_history_id=uuid.uuid4(),
            case_id=case_uuid,
            previous_status=None,
            next_status=status,
            changed_by_actor=claims.email,
        )
    )
    await session.commit()
    await session.refresh(record)
    await session.refresh(intake)
    return record, intake


async def list_pg_case_events(session: AsyncSession, case_id: uuid.UUID) -> list[dict[str, Any]]:
    """Return append-only timeline events for a case."""

    stmt = (
        select(CaseEvent)
        .where(CaseEvent.case_id == case_id)
        .order_by(CaseEvent.created_at.desc())
    )
    rows = (await session.execute(stmt)).scalars().all()
    return [
        {
            "case_event_id": str(ev.case_event_id),
            "case_id": str(ev.case_id),
            "actor": ev.actor,
            "event_type": ev.event_type,
            "metadata_json": ev.safe_metadata,
            "created_at": ev.created_at.isoformat(),
        }
        for ev in rows
    ]
