"""Evidence upload, private access, extraction jobs, and candidate fact confirmation routes."""

from __future__ import annotations

import base64
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select

from theervu.api.dependencies.auth_dependencies import (
    get_current_actor_claims,
    get_repository,
    get_storage,
)
from theervu.api.routes.cases_routes import assert_case_owner
from theervu.core.local_repository import LocalRelationalRepository, utc_now_iso
from theervu.core.security import SessionClaims
from theervu.modules.cases.cases_repository import assert_pg_case_owner
from theervu.modules.evidence.evidence_repository import (
    create_pg_evidence_with_job,
    format_pg_doc,
    format_pg_fact,
    get_owned_pg_document,
    list_pg_case_facts,
    list_pg_case_jobs,
    list_pg_documents,
)
from theervu.modules.evidence.extractor import run_evidence_extraction
from theervu.modules.evidence.models import ExtractedFact
from theervu.modules.evidence.storage_adapter import (
    EvidenceValidationError,
    LocalPrivateStorageAdapter,
)
from theervu.modules.identity.auth_repository import record_pg_audit
from theervu.modules.operations.notifications_repository import create_user_notification

evidence_router = APIRouter(tags=["Evidence & Facts"])


class EvidenceUploadPayload(BaseModel):
    case_id: str = Field(min_length=1)
    filename: str = Field(min_length=1, max_length=255)
    media_type: str = Field(default="")
    content_base64: str = Field(min_length=1, max_length=7_000_000)


class FactUpdatePayload(BaseModel):
    status: str = Field(pattern="^(confirmed|rejected|unknown)$")
    confirmed_value: str | None = Field(default=None, max_length=400)


class ConfirmFactsBatchPayload(BaseModel):
    fact_ids: list[str] = Field(default_factory=list)


def _format_doc(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["evidence_file_id"],
        "case_id": row["case_id"],
        "original_name": row["original_filename"],
        "media_type": row["media_type"],
        "size_bytes": row["file_size_bytes"],
        "checksum_sha256": row["checksum_sha256"],
        "status": row["status"],
        "uploaded_at": row["created_at"],
    }


@evidence_router.get("/documents")
async def list_documents(
    request: Request,
    case_id: str | None = Query(default=None),
    claims: SessionClaims = Depends(get_current_actor_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """List private documents belonging solely to the current user."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            case_uuid: uuid.UUID | None = None
            if case_id:
                record, _ = await assert_pg_case_owner(db_session, case_id, claims)
                case_uuid = record.case_id
            docs = await list_pg_documents(db_session, claims=claims, case_uuid=case_uuid)
        return {"documents": docs}

    if case_id:
        owned = assert_case_owner(repo, case_id, claims)
        rows = repo.execute_query(
            "SELECT * FROM evidence_files "
            "WHERE owner_user_id = ? AND case_id = ? ORDER BY created_at DESC",
            (claims.subject_id, owned["case_id"]),
        )
    else:
        rows = repo.execute_query(
            "SELECT * FROM evidence_files WHERE owner_user_id = ? ORDER BY created_at DESC",
            (claims.subject_id,),
        )
    return {"documents": [_format_doc(r) for r in rows]}


@evidence_router.post("/documents", status_code=201)
async def upload_document(
    payload: EvidenceUploadPayload,
    request: Request,
    claims: SessionClaims = Depends(get_current_actor_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
    storage: LocalPrivateStorageAdapter = Depends(get_storage),  # noqa: B008
) -> dict[str, Any]:
    """Validate, store privately, and run idempotent extraction on uploaded evidence."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        try:
            raw_bytes = base64.b64decode(payload.content_base64, validate=True)
        except Exception as exc:
            raise HTTPException(
                status_code=400,
                detail={
                    "code": "INVALID_FILE_ENCODING",
                    "message": "Invalid base64 file content.",
                },
            ) from exc
        async with session_factory() as db_session:
            record, intake = await assert_pg_case_owner(db_session, payload.case_id, claims)
            try:
                stored = storage.save_bytes(
                    original_filename=payload.filename,
                    declared_media_type=payload.media_type,
                    content=raw_bytes,
                )
            except EvidenceValidationError as exc:
                raise HTTPException(
                    status_code=400,
                    detail={"code": exc.code, "message": exc.message},
                ) from exc
            extraction = run_evidence_extraction(
                content=raw_bytes,
                media_type=stored.media_type,
                locale=record.locale,
            )
            doc = await create_pg_evidence_with_job(
                db_session,
                case_id=record.case_id,
                object_key=stored.object_key,
                original_filename=stored.safe_filename,
                media_type=stored.media_type,
                file_size_bytes=stored.size_bytes,
                checksum_sha256=stored.checksum_sha256,
                extraction_status=extraction.status,
                extractor_name=extraction.extractor_name,
                safe_failure_code=extraction.safe_failure_code,
                candidates=extraction.candidates,
            )
            if claims.role == "user":
                await create_user_notification(
                    db_session,
                    user_id=uuid.UUID(claims.subject_id),
                    kind="document",
                    title="Document uploaded",
                    message=(
                        f'"{stored.safe_filename}" uploaded to {intake.case_reference} '
                        f"(extraction: {extraction.status})."
                    ),
                    href=f"/app/cases/{intake.case_reference}",
                )
            await record_pg_audit(
                db_session,
                actor_type=claims.role,
                actor_identifier=claims.email,
                action_code="DOCUMENT_UPLOADED",
                detail_summary=(
                    f"{doc.evidence_file_id} -> {intake.case_reference} ({extraction.status})"
                ),
            )
            await db_session.commit()
            return {
                "document": format_pg_doc(doc),
                "extraction_status": extraction.status,
                "candidate_facts_count": len(extraction.candidates),
            }

    owned_case = assert_case_owner(repo, payload.case_id, claims)

    try:
        raw_bytes = base64.b64decode(payload.content_base64, validate=True)
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_FILE_ENCODING", "message": "Invalid base64 file content."},
        ) from exc

    try:
        stored = storage.save_bytes(
            original_filename=payload.filename,
            declared_media_type=payload.media_type,
            content=raw_bytes,
        )
    except EvidenceValidationError as exc:
        raise HTTPException(
            status_code=400,
            detail={"code": exc.code, "message": exc.message},
        ) from exc

    doc_id = f"DOC-{uuid.uuid4().hex[:8].upper()}"
    now = utc_now_iso()
    repo.execute_write(
        """
        INSERT INTO evidence_files (
            evidence_file_id, case_id, owner_user_id, object_key, original_filename,
            media_type, file_size_bytes, checksum_sha256, status, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'validated', ?, ?)
        """,
        (
            doc_id,
            owned_case["case_id"],
            claims.subject_id,
            stored.object_key,
            stored.safe_filename,
            stored.media_type,
            stored.size_bytes,
            stored.checksum_sha256,
            now,
            now,
        ),
    )

    # Run extraction job (candidate facts only; never auto-confirmed).
    extraction = run_evidence_extraction(
        content=raw_bytes,
        media_type=stored.media_type,
        locale=owned_case["locale"],
    )
    job_id = str(uuid.uuid4())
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
            owned_case["case_id"],
            doc_id,
            f"extract:{doc_id}",
            extraction.status,
            extraction.extractor_name,
            extraction.safe_failure_code,
            extraction.extracted_text[:800],
            now,
            now,
            now,
        ),
    )

    for candidate in extraction.candidates:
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
                owned_case["case_id"],
                doc_id,
                candidate.fact_type,
                candidate.candidate_value,
                candidate.source_page_number,
                candidate.confidence,
                now,
                now,
            ),
        )

    if claims.role == "user":
        repo.create_notification(
            user_id=claims.subject_id,
            kind="document",
            title="Document uploaded",
            message=(
                f'"{stored.safe_filename}" uploaded to {owned_case["case_reference"]} '
                f"(extraction: {extraction.status})."
            ),
            href=f"/app/cases/{owned_case['case_reference']}",
        )
    repo.record_audit(
        actor_type=claims.role,
        actor_email=claims.email,
        action="DOCUMENT_UPLOADED",
        detail=f"{doc_id} -> {owned_case['case_reference']} ({extraction.status})",
    )

    doc_row = repo.execute_one("SELECT * FROM evidence_files WHERE evidence_file_id = ?", (doc_id,))
    assert doc_row is not None
    return {
        "document": _format_doc(doc_row),
        "extraction_status": extraction.status,
        "candidate_facts_count": len(extraction.candidates),
    }


@evidence_router.get("/documents/{doc_id}")
async def download_document(
    doc_id: str,
    request: Request,
    claims: SessionClaims = Depends(get_current_actor_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
    storage: LocalPrivateStorageAdapter = Depends(get_storage),  # noqa: B008
) -> Response:
    """Download a private document only after verifying ownership."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            doc_obj = await get_owned_pg_document(db_session, doc_id=doc_id, claims=claims)
            if not doc_obj:
                raise HTTPException(status_code=404)
            content = storage.read_bytes(doc_obj.object_key)
            if content is None:
                raise HTTPException(status_code=404)
            safe_disp = (
                str(doc_obj.original_filename or "evidence")
                .replace('"', "")
                .replace("\r", "")
                .replace("\n", "")
            )
            return Response(
                content=content,
                media_type=doc_obj.media_type,
                headers={
                    "Content-Disposition": f'attachment; filename="{safe_disp}"',
                    "Cache-Control": "private, no-store",
                    "X-Content-Type-Options": "nosniff",
                },
            )

    doc = repo.execute_one(
        "SELECT * FROM evidence_files WHERE evidence_file_id = ? AND owner_user_id = ?",
        (doc_id, claims.subject_id),
    )
    if not doc:
        raise HTTPException(status_code=404)

    content = storage.read_bytes(doc["object_key"])
    if content is None:
        raise HTTPException(status_code=404)

    safe_disp = str(doc["original_filename"]).replace('"', "").replace("\r", "").replace("\n", "")
    return Response(
        content=content,
        media_type=doc["media_type"],
        headers={
            "Content-Disposition": f'attachment; filename="{safe_disp}"',
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@evidence_router.delete("/documents/{doc_id}")
async def delete_document(
    doc_id: str,
    request: Request,
    claims: SessionClaims = Depends(get_current_actor_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
    storage: LocalPrivateStorageAdapter = Depends(get_storage),  # noqa: B008
) -> dict[str, bool]:
    """Delete an owned document from metadata and private storage."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            doc_obj = await get_owned_pg_document(db_session, doc_id=doc_id, claims=claims)
            if not doc_obj:
                raise HTTPException(status_code=404)
            doc_obj.deleted_at = datetime.now(UTC)
            obj_key = doc_obj.object_key
            await record_pg_audit(
                db_session,
                actor_type=claims.role,
                actor_identifier=claims.email,
                action_code="DOCUMENT_DELETED",
                detail_summary=f"Soft-deleted {doc_id}",
            )
            await db_session.commit()
        storage.delete_object(obj_key)
        return {"ok": True}

    doc = repo.execute_one(
        "SELECT * FROM evidence_files WHERE evidence_file_id = ? AND owner_user_id = ?",
        (doc_id, claims.subject_id),
    )
    if not doc:
        raise HTTPException(status_code=404)

    repo.execute_write("DELETE FROM extracted_facts WHERE evidence_file_id = ?", (doc_id,))
    repo.execute_write("DELETE FROM evidence_jobs WHERE evidence_file_id = ?", (doc_id,))
    repo.execute_write("DELETE FROM evidence_files WHERE evidence_file_id = ?", (doc_id,))
    storage.delete_object(doc["object_key"])
    repo.record_audit(
        actor_type=claims.role,
        actor_email=claims.email,
        action="DOCUMENT_DELETED",
        detail=f"Deleted {doc_id}",
    )
    return {"ok": True}


@evidence_router.get("/cases/{case_id}/processing")
async def get_case_processing(
    case_id: str,
    request: Request,
    claims: SessionClaims = Depends(get_current_actor_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Return safe extraction job statuses for an owned case."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            record, _ = await assert_pg_case_owner(db_session, case_id, claims)
            jobs = await list_pg_case_jobs(db_session, record.case_id)
        return {"jobs": jobs}

    owned = assert_case_owner(repo, case_id, claims)
    jobs = repo.execute_query(
        """
        SELECT j.*, e.original_filename, e.media_type
        FROM evidence_jobs j
        JOIN evidence_files e ON e.evidence_file_id = j.evidence_file_id
        WHERE j.case_id = ?
        ORDER BY j.created_at DESC
        """,
        (owned["case_id"],),
    )
    return {"jobs": jobs}


@evidence_router.get("/cases/{case_id}/facts")
async def get_case_facts(
    case_id: str,
    request: Request,
    claims: SessionClaims = Depends(get_current_actor_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Return candidate and confirmed facts separately for explicit user review."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            record, _ = await assert_pg_case_owner(db_session, case_id, claims)
            facts = await list_pg_case_facts(db_session, record.case_id)
        return {"facts": facts}

    owned = assert_case_owner(repo, case_id, claims)
    facts = repo.execute_query(
        "SELECT * FROM extracted_facts WHERE case_id = ? ORDER BY created_at DESC",
        (owned["case_id"],),
    )
    return {"facts": facts}


@evidence_router.patch("/cases/{case_id}/facts/{fact_id}")
async def review_fact(
    case_id: str,
    fact_id: str,
    payload: FactUpdatePayload,
    request: Request,
    claims: SessionClaims = Depends(get_current_actor_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Confirm, edit, reject, or mark a candidate fact as unknown."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        try:
            fact_uuid = uuid.UUID(fact_id)
        except ValueError as exc:
            raise HTTPException(status_code=404) from exc
        async with session_factory() as db_session:
            record, _ = await assert_pg_case_owner(db_session, case_id, claims)
            fact_obj = (
                await db_session.execute(
                    select(ExtractedFact).where(
                        ExtractedFact.extracted_fact_id == fact_uuid,
                        ExtractedFact.case_id == record.case_id,
                    )
                )
            ).scalar_one_or_none()
            if not fact_obj:
                raise HTTPException(status_code=404)
            fact_obj.status = payload.status
            if payload.status == "confirmed":
                fact_obj.confirmed_value = (
                    payload.confirmed_value.strip()
                    if payload.confirmed_value
                    else fact_obj.candidate_value
                )
                fact_obj.confirmed_at = datetime.now(UTC)
            else:
                fact_obj.confirmed_value = None
                fact_obj.confirmed_at = None
            await db_session.commit()
            await db_session.refresh(fact_obj)
            return {"fact": format_pg_fact(fact_obj)}

    owned = assert_case_owner(repo, case_id, claims)
    fact = repo.execute_one(
        "SELECT * FROM extracted_facts WHERE fact_id = ? AND case_id = ?",
        (fact_id, owned["case_id"]),
    )
    if not fact:
        raise HTTPException(status_code=404)

    now = utc_now_iso()
    confirmed_val = (
        (payload.confirmed_value.strip() if payload.confirmed_value else fact["candidate_value"])
        if payload.status == "confirmed"
        else None
    )
    confirmed_at = now if payload.status == "confirmed" else None

    repo.execute_write(
        """
        UPDATE extracted_facts
        SET status = ?, confirmed_value = ?, confirmed_at = ?, updated_at = ?
        WHERE fact_id = ?
        """,
        (payload.status, confirmed_val, confirmed_at, now, fact_id),
    )
    updated = repo.execute_one("SELECT * FROM extracted_facts WHERE fact_id = ?", (fact_id,))
    return {"fact": updated}


@evidence_router.post("/cases/{case_id}/facts/confirm")
async def confirm_facts_batch(
    case_id: str,
    payload: ConfirmFactsBatchPayload,
    request: Request,
    claims: SessionClaims = Depends(get_current_actor_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Explicitly confirm selected facts for a case."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        now_dt = datetime.now(UTC)
        confirmed_count = 0
        async with session_factory() as db_session:
            record, _ = await assert_pg_case_owner(db_session, case_id, claims)
            for fid in payload.fact_ids:
                try:
                    fact_uuid = uuid.UUID(fid)
                except ValueError:
                    continue
                fact_obj = (
                    await db_session.execute(
                        select(ExtractedFact).where(
                            ExtractedFact.extracted_fact_id == fact_uuid,
                            ExtractedFact.case_id == record.case_id,
                        )
                    )
                ).scalar_one_or_none()
                if fact_obj:
                    fact_obj.status = "confirmed"
                    fact_obj.confirmed_value = fact_obj.confirmed_value or fact_obj.candidate_value
                    fact_obj.confirmed_at = now_dt
                    confirmed_count += 1
            await db_session.commit()
        return {"ok": True, "confirmed_count": confirmed_count}

    owned = assert_case_owner(repo, case_id, claims)
    now = utc_now_iso()
    confirmed_count = 0
    for fid in payload.fact_ids:
        fact = repo.execute_one(
            "SELECT * FROM extracted_facts WHERE fact_id = ? AND case_id = ?",
            (fid, owned["case_id"]),
        )
        if fact:
            val = fact["confirmed_value"] or fact["candidate_value"]
            repo.execute_write(
                """
                UPDATE extracted_facts
                SET status = 'confirmed', confirmed_value = ?, confirmed_at = ?, updated_at = ?
                WHERE fact_id = ?
                """,
                (val, now, now, fid),
            )
            confirmed_count += 1
    return {"ok": True, "confirmed_count": confirmed_count}
