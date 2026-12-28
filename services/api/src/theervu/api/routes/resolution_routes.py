"""Classification, deterministic resolution guidance, RAG citations, drafts, and feedback."""

from __future__ import annotations

import uuid
from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select

from theervu.api.dependencies.auth_dependencies import (
    get_current_actor_claims,
    get_repository,
)
from theervu.api.routes.cases_routes import assert_case_owner
from theervu.core.local_repository import LocalRelationalRepository, utc_now_iso
from theervu.core.security import SessionClaims
from theervu.modules.cases.cases_repository import assert_pg_case_owner
from theervu.modules.classification.classifier import classify_problem
from theervu.modules.evidence.evidence_repository import get_confirmed_pg_facts_map
from theervu.modules.evidence.models import EvidenceFile
from theervu.modules.knowledge.pg_rag_service import (
    evaluate_pg_resolution_rules,
    retrieve_pg_approved_knowledge,
)
from theervu.modules.knowledge.rag_service import retrieve_approved_knowledge
from theervu.modules.operations.models import UserFeedback
from theervu.modules.resolution.draft_service import build_complaint_draft
from theervu.modules.resolution.llm_adapter import ExternalHttpLlmAdapter
from theervu.modules.resolution.models import (
    ComplaintDraft,
    ComplaintDraftVersion,
    ResolutionActionPlan,
    ResolutionRuleExecution,
)
from theervu.modules.resolution.rules_engine import evaluate_resolution_rules

resolution_router = APIRouter(tags=["Resolution & Drafts"])


class DraftSaveRequest(BaseModel):
    recipient_label: str = Field(min_length=2, max_length=250)
    subject_line: str = Field(min_length=4, max_length=300)
    body_text: str = Field(min_length=20, max_length=8000)


class FeedbackRequest(BaseModel):
    display_name: str = Field(min_length=2, max_length=80)
    context: str = Field(min_length=2, max_length=80)
    quote: str = Field(min_length=10, max_length=500)
    rating: int = Field(ge=1, le=5)


def _confirmed_facts_map(repo: LocalRelationalRepository, case_uuid: str) -> dict[str, str]:
    rows = repo.execute_query(
        """
        SELECT fact_type, confirmed_value
        FROM extracted_facts
        WHERE case_id = ? AND status = 'confirmed' AND confirmed_value IS NOT NULL
        """,
        (case_uuid,),
    )
    result: dict[str, str] = {}
    for row in rows:
        result[str(row["fact_type"])] = str(row["confirmed_value"])
    return result


@resolution_router.post("/cases/{case_id}/classify")
async def classify_case(
    case_id: str,
    request: Request,
    claims: SessionClaims = Depends(get_current_actor_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Classify an owned case using confirmed facts and bilingual signals."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            record, intake = await assert_pg_case_owner(db_session, case_id, claims)
            facts = await get_confirmed_pg_facts_map(db_session, record.case_id)
            meta = dict(intake.guided_answers or {})
            result = classify_problem(
                description=intake.problem_description,
                selected_category_label=str(meta.get("category_label") or record.category or ""),
                confirmed_facts=facts,
                locale=record.locale,
            )
            return {"classification": asdict(result)}

    owned = assert_case_owner(repo, case_id, claims)
    facts = _confirmed_facts_map(repo, owned["case_id"])
    result = classify_problem(
        description=owned["description"],
        selected_category_label=owned["category_label"],
        confirmed_facts=facts,
        locale=owned["locale"],
    )
    return {"classification": asdict(result)}


@resolution_router.post("/cases/{case_id}/guidance")
async def generate_case_guidance(
    case_id: str,
    request: Request,
    claims: SessionClaims = Depends(get_current_actor_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Evaluate deterministic rules and retrieve approved RAG sources for an owned case."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            record, intake = await assert_pg_case_owner(db_session, case_id, claims)
            facts = await get_confirmed_pg_facts_map(db_session, record.case_id)
            doc_rows = (
                await db_session.execute(
                    select(EvidenceFile.original_filename).where(
                        EvidenceFile.case_id == record.case_id,
                        EvidenceFile.deleted_at.is_(None),
                    )
                )
            ).scalars().all()
            filenames = [str(f or "") for f in doc_rows if f]
            meta = dict(intake.guided_answers or {})
            category_code = str(record.category or "")
            category_label = str(meta.get("category_label") or category_code)
            rule_eval, rule_uuid = await evaluate_pg_resolution_rules(
                db_session,
                category_code=category_code,
                confirmed_facts=facts,
                uploaded_filenames=filenames,
                locale=record.locale,
            )
            rag = await retrieve_pg_approved_knowledge(
                db_session,
                query=f"{category_label} {intake.title} {intake.problem_description}",
                category_code=category_code,
                jurisdiction_code=str(record.jurisdiction or "IN-TN"),
                locale=record.locale,
            )
            adapter = ExternalHttpLlmAdapter()
            explanation = adapter.generate_grounded_reply(
                question=f"Explain next steps for: {intake.title}",
                locale=record.locale,
                sources=rag.applicable_sources,
                confirmed_facts=facts,
            )
            db_session.add(
                ResolutionRuleExecution(
                    resolution_rule_execution_id=uuid.uuid4(),
                    case_id=record.case_id,
                    knowledge_rule_id=rule_uuid,
                    rule_key=rule_eval.rule_key,
                    rule_version=rule_eval.rule_version,
                    matched=rule_eval.matched,
                    evaluation_output=asdict(rule_eval),
                )
            )
            db_session.add(
                ResolutionActionPlan(
                    resolution_action_plan_id=uuid.uuid4(),
                    case_id=record.case_id,
                    summary_text=explanation.answer_text,
                    likely_route=rule_eval.route_name,
                    official_url=rule_eval.official_url,
                    missing_information=rule_eval.missing_information,
                    evidence_checklist={
                        "required": rule_eval.evidence_checklist,
                        "uploaded": filenames,
                    },
                    next_steps=rule_eval.next_steps,
                    limitations_note=rule_eval.limitations_note,
                    status="ready" if not rag.abstained else "insufficient_verified_sources",
                )
            )
            if record.status == "submitted":
                record.status = "guidance_ready"
            await db_session.commit()
            return {
                "case_reference": intake.case_reference,
                "confirmed_facts": facts,
                "rule_result": asdict(rule_eval),
                "rag_sources": [asdict(s) for s in rag.applicable_sources],
                "rag_abstained": rag.abstained,
                "rag_abstain_reason": rag.abstain_reason,
                "explanation": asdict(explanation),
            }

    owned = assert_case_owner(repo, case_id, claims)
    facts = _confirmed_facts_map(repo, owned["case_id"])
    docs = repo.execute_query(
        "SELECT original_filename FROM evidence_files WHERE case_id = ?",
        (owned["case_id"],),
    )
    filenames = [str(d["original_filename"]) for d in docs]

    rule_eval = evaluate_resolution_rules(
        repo,
        category_code=owned["category_code"],
        confirmed_facts=facts,
        uploaded_filenames=filenames,
        locale=owned["locale"],
    )
    rag = retrieve_approved_knowledge(
        repo,
        query=f"{owned['category_label']} {owned['title']} {owned['description']}",
        category_code=owned["category_code"],
        jurisdiction_code=owned["jurisdiction_code"],
        locale=owned["locale"],
    )
    adapter = ExternalHttpLlmAdapter()
    explanation = adapter.generate_grounded_reply(
        question=f"Explain next steps for: {owned['title']}",
        locale=owned["locale"],
        sources=rag.applicable_sources,
        confirmed_facts=facts,
    )

    if owned["status"] == "submitted":
        repo.execute_write(
            "UPDATE cases SET status = 'guidance_ready', updated_at = ? WHERE case_id = ?",
            (utc_now_iso(), owned["case_id"]),
        )

    return {
        "case_reference": owned["case_reference"],
        "confirmed_facts": facts,
        "rule_result": asdict(rule_eval),
        "rag_sources": [asdict(s) for s in rag.applicable_sources],
        "rag_abstained": rag.abstained,
        "rag_abstain_reason": rag.abstain_reason,
        "explanation": asdict(explanation),
    }


@resolution_router.get("/cases/{case_id}/drafts")
async def list_case_drafts(
    case_id: str,
    request: Request,
    claims: SessionClaims = Depends(get_current_actor_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Return editable complaint drafts and version history for an owned case."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            record, _ = await assert_pg_case_owner(db_session, case_id, claims)
            draft_rows = (
                await db_session.execute(
                    select(ComplaintDraft)
                    .where(ComplaintDraft.case_id == record.case_id)
                    .order_by(ComplaintDraft.updated_at.desc())
                )
            ).scalars().all()
            drafts = [
                {
                    "draft_id": str(d.complaint_draft_id),
                    "case_id": str(d.case_id),
                    "locale": d.locale,
                    "recipient_label": d.recipient_label,
                    "subject_line": d.subject_line,
                    "body_text": d.body_text,
                    "current_version": d.current_version,
                    "status": d.status,
                    "created_at": d.created_at.isoformat(),
                    "updated_at": d.updated_at.isoformat(),
                }
                for d in draft_rows
            ]
            pg_versions: list[dict[str, Any]] = []
            if draft_rows:
                ver_rows = (
                    await db_session.execute(
                        select(ComplaintDraftVersion)
                        .where(
                            ComplaintDraftVersion.complaint_draft_id
                            == draft_rows[0].complaint_draft_id
                        )
                        .order_by(ComplaintDraftVersion.version_number.desc())
                    )
                ).scalars().all()
                pg_versions = [
                    {
                        "version_id": str(v.complaint_draft_version_id),
                        "draft_id": str(v.complaint_draft_id),
                        "version_number": v.version_number,
                        "subject_line": v.subject_line,
                        "body_text": v.body_text,
                        "created_at": v.created_at.isoformat(),
                    }
                    for v in ver_rows
                ]
            return {"drafts": drafts, "versions": pg_versions}

    owned = assert_case_owner(repo, case_id, claims)
    drafts = repo.execute_query(
        "SELECT * FROM complaint_drafts WHERE case_id = ? ORDER BY updated_at DESC",
        (owned["case_id"],),
    )
    versions: list[dict[str, Any]] = []
    if drafts:
        versions = repo.execute_query(
            "SELECT * FROM complaint_draft_versions "
            "WHERE draft_id = ? ORDER BY version_number DESC",
            (drafts[0]["draft_id"],),
        )
    return {"drafts": drafts, "versions": versions}


@resolution_router.post("/cases/{case_id}/drafts", status_code=201)
async def create_or_regenerate_draft(
    case_id: str,
    request: Request,
    claims: SessionClaims = Depends(get_current_actor_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Generate an editable complaint draft strictly from confirmed facts."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            record, intake = await assert_pg_case_owner(db_session, case_id, claims)
            facts = await get_confirmed_pg_facts_map(db_session, record.case_id)
            doc_rows = (
                await db_session.execute(
                    select(EvidenceFile.original_filename).where(
                        EvidenceFile.case_id == record.case_id,
                        EvidenceFile.deleted_at.is_(None),
                    )
                )
            ).scalars().all()
            filenames = [str(f or "") for f in doc_rows if f]
            meta = dict(intake.guided_answers or {})
            category_code = str(record.category or "")
            category_label = str(meta.get("category_label") or category_code)
            rule_eval, _ = await evaluate_pg_resolution_rules(
                db_session,
                category_code=category_code,
                confirmed_facts=facts,
                uploaded_filenames=filenames,
                locale=record.locale,
            )
            generated = build_complaint_draft(
                locale=record.locale,
                user_name=claims.full_name,
                case_reference=intake.case_reference,
                title=intake.title,
                category_label=category_label,
                description=intake.problem_description,
                confirmed_facts=facts,
                evidence_filenames=filenames,
                route_name=rule_eval.route_name,
            )
            draft_obj = ComplaintDraft(
                complaint_draft_id=uuid.uuid4(),
                case_id=record.case_id,
                locale=record.locale,
                recipient_label=generated.recipient_label,
                subject_line=generated.subject_line,
                body_text=generated.body_text,
                current_version=1,
                status="draft",
            )
            db_session.add(draft_obj)
            await db_session.flush()
            db_session.add(
                ComplaintDraftVersion(
                    complaint_draft_version_id=uuid.uuid4(),
                    complaint_draft_id=draft_obj.complaint_draft_id,
                    version_number=1,
                    subject_line=generated.subject_line,
                    body_text=generated.body_text,
                )
            )
            record.status = "prepared"
            await db_session.commit()
            await db_session.refresh(draft_obj)
            return {
                "draft": {
                    "draft_id": str(draft_obj.complaint_draft_id),
                    "case_id": str(draft_obj.case_id),
                    "locale": draft_obj.locale,
                    "recipient_label": draft_obj.recipient_label,
                    "subject_line": draft_obj.subject_line,
                    "body_text": draft_obj.body_text,
                    "current_version": draft_obj.current_version,
                    "status": draft_obj.status,
                    "created_at": draft_obj.created_at.isoformat(),
                    "updated_at": draft_obj.updated_at.isoformat(),
                }
            }

    owned = assert_case_owner(repo, case_id, claims)
    facts = _confirmed_facts_map(repo, owned["case_id"])
    docs = repo.execute_query(
        "SELECT original_filename FROM evidence_files WHERE case_id = ?",
        (owned["case_id"],),
    )
    filenames = [str(d["original_filename"]) for d in docs]
    rule_eval = evaluate_resolution_rules(
        repo,
        category_code=owned["category_code"],
        confirmed_facts=facts,
        uploaded_filenames=filenames,
        locale=owned["locale"],
    )
    generated = build_complaint_draft(
        locale=owned["locale"],
        user_name=claims.full_name,
        case_reference=owned["case_reference"],
        title=owned["title"],
        category_label=owned["category_label"],
        description=owned["description"],
        confirmed_facts=facts,
        evidence_filenames=filenames,
        route_name=rule_eval.route_name,
    )

    draft_id = str(uuid.uuid4())
    now = utc_now_iso()
    repo.execute_write(
        """
        INSERT INTO complaint_drafts (
            draft_id, case_id, owner_user_id, locale, recipient_label,
            subject_line, body_text, current_version, status, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, 1, 'draft', ?, ?)
        """,
        (
            draft_id,
            owned["case_id"],
            claims.subject_id,
            owned["locale"],
            generated.recipient_label,
            generated.subject_line,
            generated.body_text,
            now,
            now,
        ),
    )
    repo.execute_write(
        """
        INSERT INTO complaint_draft_versions (
            version_id, draft_id, version_number, subject_line, body_text, created_at
        ) VALUES (?, ?, 1, ?, ?, ?)
        """,
        (str(uuid.uuid4()), draft_id, generated.subject_line, generated.body_text, now),
    )
    repo.execute_write(
        "UPDATE cases SET status = 'prepared', updated_at = ? WHERE case_id = ?",
        (now, owned["case_id"]),
    )
    draft_row = repo.execute_one("SELECT * FROM complaint_drafts WHERE draft_id = ?", (draft_id,))
    return {"draft": draft_row}


@resolution_router.patch("/cases/{case_id}/drafts/{draft_id}")
async def update_draft(
    case_id: str,
    draft_id: str,
    payload: DraftSaveRequest,
    request: Request,
    claims: SessionClaims = Depends(get_current_actor_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Save user edits to a complaint draft and increment immutable version history."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        try:
            draft_uuid = uuid.UUID(draft_id)
        except ValueError as exc:
            raise HTTPException(status_code=404) from exc
        async with session_factory() as db_session:
            record, _ = await assert_pg_case_owner(db_session, case_id, claims)
            draft_obj = (
                await db_session.execute(
                    select(ComplaintDraft).where(
                        ComplaintDraft.complaint_draft_id == draft_uuid,
                        ComplaintDraft.case_id == record.case_id,
                    )
                )
            ).scalar_one_or_none()
            if not draft_obj:
                raise HTTPException(status_code=404)
            draft_obj.recipient_label = payload.recipient_label.strip()
            draft_obj.subject_line = payload.subject_line.strip()
            draft_obj.body_text = payload.body_text.strip()
            draft_obj.current_version = draft_obj.current_version + 1
            db_session.add(
                ComplaintDraftVersion(
                    complaint_draft_version_id=uuid.uuid4(),
                    complaint_draft_id=draft_obj.complaint_draft_id,
                    version_number=draft_obj.current_version,
                    subject_line=draft_obj.subject_line,
                    body_text=draft_obj.body_text,
                )
            )
            await db_session.commit()
            await db_session.refresh(draft_obj)
            ver_rows = (
                await db_session.execute(
                    select(ComplaintDraftVersion)
                    .where(
                        ComplaintDraftVersion.complaint_draft_id
                        == draft_obj.complaint_draft_id
                    )
                    .order_by(ComplaintDraftVersion.version_number.desc())
                )
            ).scalars().all()
            return {
                "draft": {
                    "draft_id": str(draft_obj.complaint_draft_id),
                    "case_id": str(draft_obj.case_id),
                    "locale": draft_obj.locale,
                    "recipient_label": draft_obj.recipient_label,
                    "subject_line": draft_obj.subject_line,
                    "body_text": draft_obj.body_text,
                    "current_version": draft_obj.current_version,
                    "status": draft_obj.status,
                    "created_at": draft_obj.created_at.isoformat(),
                    "updated_at": draft_obj.updated_at.isoformat(),
                },
                "versions": [
                    {
                        "version_id": str(v.complaint_draft_version_id),
                        "draft_id": str(v.complaint_draft_id),
                        "version_number": v.version_number,
                        "subject_line": v.subject_line,
                        "body_text": v.body_text,
                        "created_at": v.created_at.isoformat(),
                    }
                    for v in ver_rows
                ],
            }

    owned = assert_case_owner(repo, case_id, claims)
    existing = repo.execute_one(
        "SELECT * FROM complaint_drafts WHERE draft_id = ? AND case_id = ?",
        (draft_id, owned["case_id"]),
    )
    if not existing:
        raise HTTPException(status_code=404)

    next_version = int(existing["current_version"]) + 1
    now = utc_now_iso()
    repo.execute_write(
        """
        UPDATE complaint_drafts
        SET recipient_label = ?, subject_line = ?, body_text = ?,
            current_version = ?, updated_at = ?
        WHERE draft_id = ?
        """,
        (
            payload.recipient_label.strip(),
            payload.subject_line.strip(),
            payload.body_text.strip(),
            next_version,
            now,
            draft_id,
        ),
    )
    repo.execute_write(
        """
        INSERT INTO complaint_draft_versions (
            version_id, draft_id, version_number, subject_line, body_text, created_at
        ) VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            str(uuid.uuid4()),
            draft_id,
            next_version,
            payload.subject_line.strip(),
            payload.body_text.strip(),
            now,
        ),
    )
    updated = repo.execute_one("SELECT * FROM complaint_drafts WHERE draft_id = ?", (draft_id,))
    versions = repo.execute_query(
        "SELECT * FROM complaint_draft_versions WHERE draft_id = ? ORDER BY version_number DESC",
        (draft_id,),
    )
    return {"draft": updated, "versions": versions}


@resolution_router.post("/cases/{case_id}/feedback", status_code=201)
async def submit_case_feedback(
    case_id: str,
    payload: FeedbackRequest,
    request: Request,
    claims: SessionClaims = Depends(get_current_actor_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Submit genuine user feedback into the admin moderation queue (pending approval)."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            record, _ = await assert_pg_case_owner(db_session, case_id, claims)
            fb = UserFeedback(
                user_feedback_id=uuid.uuid4(),
                case_id=record.case_id,
                display_name=payload.display_name.strip(),
                context_label=payload.context.strip(),
                quote_text=payload.quote.strip(),
                rating=payload.rating,
                moderation_status="pending",
            )
            db_session.add(fb)
            await db_session.commit()
            return {
                "ok": True,
                "review_id": str(fb.user_feedback_id),
                "status": "pending",
            }

    _ = assert_case_owner(repo, case_id, claims)
    review_id = str(uuid.uuid4())
    now = utc_now_iso()
    repo.execute_write(
        """
        INSERT INTO reviews (review_id, display_name, context, quote, rating, status, created_at)
        VALUES (?, ?, ?, ?, ?, 'pending', ?)
        """,
        (
            review_id,
            payload.display_name.strip(),
            payload.context.strip(),
            payload.quote.strip(),
            payload.rating,
            now,
        ),
    )
    return {"ok": True, "review_id": review_id, "status": "pending"}
