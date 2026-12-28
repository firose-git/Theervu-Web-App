"""Live PostgreSQL integration tests for cases, evidence, facts, RAG, drafts, chat, and admin."""

from __future__ import annotations

import base64
import uuid
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, select

from theervu.api.application import application
from theervu.core.app_config import application_settings
from theervu.core.database_connection import (
    create_database_engine,
    create_database_session_factory,
)
from theervu.modules.cases.models import (
    CaseEvent,
    CaseIntakeDetail,
    CaseParty,
    CaseRecord,
    CaseStatusHistory,
)
from theervu.modules.chatbot.models import (
    AiProcessingRecord,
    ChatConversation,
    ChatMessage,
    ChatMessageSource,
)
from theervu.modules.evidence.models import (
    EvidenceFile,
    EvidenceProcessingJob,
    ExtractedFact,
)
from theervu.modules.evidence.storage_adapter import LocalPrivateStorageAdapter
from theervu.modules.identity.models import (
    IdentityAuthenticationSession,
    IdentityUser,
    IdentityUserProfile,
)
from theervu.modules.operations.models import AuditLogEntry, UserNotification
from theervu.modules.resolution.models import (
    ComplaintDraft,
    ComplaintDraftVersion,
    ResolutionActionPlan,
    ResolutionRuleExecution,
)


@pytest.mark.asyncio
async def test_full_platform_postgresql_lifecycle_and_idor(tmp_path: Path) -> None:
    """Verify full user journey and cross-user isolation against live PostgreSQL."""

    if application_settings.database_url is None:
        pytest.skip("DATABASE_URL is not configured.")

    engine = create_database_engine()
    assert engine is not None
    session_factory = create_database_session_factory(engine)
    application.state.storage = LocalPrivateStorageAdapter(tmp_path / "pg_evidence")

    suffix = uuid.uuid4().hex[:10]
    email_a = f"pgfull-a-{suffix}@theervu.local"
    email_b = f"pgfull-b-{suffix}@theervu.local"
    password = "PgFullUser#2026"
    created_user_ids: list[uuid.UUID] = []
    created_case_ids: list[uuid.UUID] = []
    created_conv_ids: list[uuid.UUID] = []

    try:
        async with application.router.lifespan_context(application):
            transport = ASGITransport(app=application)
            async with (
                AsyncClient(transport=transport, base_url="http://localhost") as client_a,
                AsyncClient(transport=transport, base_url="http://localhost") as client_b,
            ):
                # 1. Register User A & User B
                reg_a = await client_a.post(
                    "/api/v1/auth/register",
                    json={
                        "full_name": "PG Full A",
                        "email": email_a,
                        "password": password,
                        "confirm_password": password,
                        "preferred_locale": "en",
                    },
                )
                assert reg_a.status_code == 201
                user_a_id = uuid.UUID(reg_a.json()["user"]["id"])
                created_user_ids.append(user_a_id)

                reg_b = await client_b.post(
                    "/api/v1/auth/register",
                    json={
                        "full_name": "PG Full B",
                        "email": email_b,
                        "password": password,
                        "confirm_password": password,
                        "preferred_locale": "en",
                    },
                )
                assert reg_b.status_code == 201
                user_b_id = uuid.UUID(reg_b.json()["user"]["id"])
                created_user_ids.append(user_b_id)

                # 2. User A creates a case
                create_case = await client_a.post(
                    "/api/v1/cases",
                    json={
                        "title": "Refund not received after order cancellation",
                        "category": "Refund or replacement",
                        "description": (
                            "Paid Rs. 2500 for order ORD-PG-991 and cancelled 10 days ago. "
                            "Seller has not refunded the money yet."
                        ),
                        "locale": "en",
                        "seller_or_brand": "Example Store",
                        "order_reference": "ORD-PG-991",
                        "amount": "2500",
                        "status": "submitted",
                    },
                )
                assert create_case.status_code == 201, create_case.text
                case_ref = create_case.json()["case"]["case_reference"]
                case_uuid = uuid.UUID(create_case.json()["case"]["case_id"])
                created_case_ids.append(case_uuid)

                # 3. Cross-user isolation: User B cannot read User A's case
                idor_case = await client_b.get(f"/api/v1/cases/{case_ref}")
                assert idor_case.status_code == 404

                # 4. Upload safe text evidence to User A's case
                sample_text = (
                    b"Invoice ORD-PG-991\nAmount: Rs. 2500\nDate: 2026-12-10\n"
                    b"Status: Cancelled, refund pending.\n"
                )
                upload_res = await client_a.post(
                    "/api/v1/documents",
                    json={
                        "case_id": case_ref,
                        "filename": "receipt.txt",
                        "media_type": "text/plain",
                        "content_base64": base64.b64encode(sample_text).decode("ascii"),
                    },
                )
                assert upload_res.status_code == 201, upload_res.text
                doc_id = upload_res.json()["document"]["id"]

                # User B cannot download User A's evidence
                idor_doc = await client_b.get(f"/api/v1/documents/{doc_id}")
                assert idor_doc.status_code == 404

                # 5. Inspect processing job & facts
                proc_res = await client_a.get(f"/api/v1/cases/{case_ref}/processing")
                assert proc_res.status_code == 200
                assert len(proc_res.json()["jobs"]) == 1

                facts_res = await client_a.get(f"/api/v1/cases/{case_ref}/facts")
                assert facts_res.status_code == 200
                assert len(facts_res.json()["facts"]) >= 1

                # 6. Generate guidance (rules + RAG abstain safely when no PG sources seeded)
                guidance_res = await client_a.post(f"/api/v1/cases/{case_ref}/guidance")
                assert guidance_res.status_code == 200, guidance_res.text
                assert "rule_result" in guidance_res.json()
                assert "explanation" in guidance_res.json()

                # 7. Create & edit complaint draft
                draft_res = await client_a.post(f"/api/v1/cases/{case_ref}/drafts")
                assert draft_res.status_code == 201, draft_res.text
                draft_id = draft_res.json()["draft"]["draft_id"]

                patch_draft = await client_a.patch(
                    f"/api/v1/cases/{case_ref}/drafts/{draft_id}",
                    json={
                        "recipient_label": "Grievance Officer, Example Store",
                        "subject_line": "Refund request for ORD-PG-991",
                        "body_text": (
                            "Dear Grievance Officer, please process my refund of Rs. 2500 "
                            "for cancelled order ORD-PG-991 at the earliest."
                        ),
                    },
                )
                assert patch_draft.status_code == 200
                assert patch_draft.json()["draft"]["current_version"] == 2
                assert len(patch_draft.json()["versions"]) == 2

                # 8. Chatbot conversation + FAQ message + cross-user denial
                conv_res = await client_a.post(
                    "/api/v1/chat/conversations",
                    json={"case_id": case_ref, "locale": "en"},
                )
                assert conv_res.status_code == 201
                conv_id = conv_res.json()["conversation_id"]
                created_conv_ids.append(uuid.UUID(conv_id))

                msg_res = await client_a.post(
                    f"/api/v1/chat/conversations/{conv_id}/messages",
                    json={"message": "How does THEERVU work?", "locale": "en"},
                )
                assert msg_res.status_code == 201
                assert "assistant_message" in msg_res.json()

                idor_chat = await client_b.get(f"/api/v1/chat/conversations/{conv_id}/messages")
                assert idor_chat.status_code == 404

                # 9. Admin RBAC protection: unauthenticated / user cannot access /admin/overview
                unauth_admin = await client_a.get("/api/v1/admin/overview")
                assert unauth_admin.status_code == 401
    finally:
        async with session_factory() as cleanup:
            if created_conv_ids:
                msg_subq = select(ChatMessage.chat_message_id).where(
                    ChatMessage.chat_conversation_id.in_(created_conv_ids)
                )
                await cleanup.execute(
                    delete(ChatMessageSource).where(
                        ChatMessageSource.chat_message_id.in_(msg_subq)
                    )
                )
                await cleanup.execute(
                    delete(ChatMessage).where(
                        ChatMessage.chat_conversation_id.in_(created_conv_ids)
                    )
                )
                await cleanup.execute(
                    delete(ChatConversation).where(
                        ChatConversation.chat_conversation_id.in_(created_conv_ids)
                    )
                )
            if created_case_ids:
                await cleanup.execute(
                    delete(AiProcessingRecord).where(
                        AiProcessingRecord.case_id.in_(created_case_ids)
                    )
                )
                await cleanup.execute(
                    delete(ComplaintDraftVersion).where(
                        ComplaintDraftVersion.complaint_draft_id.in_(
                            select(ComplaintDraft.complaint_draft_id).where(
                                ComplaintDraft.case_id.in_(created_case_ids)
                            )
                        )
                    )
                )
                await cleanup.execute(
                    delete(ComplaintDraft).where(ComplaintDraft.case_id.in_(created_case_ids))
                )
                await cleanup.execute(
                    delete(ResolutionRuleExecution).where(
                        ResolutionRuleExecution.case_id.in_(created_case_ids)
                    )
                )
                await cleanup.execute(
                    delete(ResolutionActionPlan).where(
                        ResolutionActionPlan.case_id.in_(created_case_ids)
                    )
                )
                await cleanup.execute(
                    delete(ExtractedFact).where(ExtractedFact.case_id.in_(created_case_ids))
                )
                await cleanup.execute(
                    delete(EvidenceProcessingJob).where(
                        EvidenceProcessingJob.case_id.in_(created_case_ids)
                    )
                )
                await cleanup.execute(
                    delete(EvidenceFile).where(EvidenceFile.case_id.in_(created_case_ids))
                )
                await cleanup.execute(
                    delete(CaseStatusHistory).where(CaseStatusHistory.case_id.in_(created_case_ids))
                )
                await cleanup.execute(
                    delete(CaseEvent).where(CaseEvent.case_id.in_(created_case_ids))
                )
                await cleanup.execute(
                    delete(CaseParty).where(CaseParty.case_id.in_(created_case_ids))
                )
                await cleanup.execute(
                    delete(CaseIntakeDetail).where(CaseIntakeDetail.case_id.in_(created_case_ids))
                )
                await cleanup.execute(
                    delete(CaseRecord).where(CaseRecord.case_id.in_(created_case_ids))
                )
            if created_user_ids:
                await cleanup.execute(
                    delete(UserNotification).where(UserNotification.user_id.in_(created_user_ids))
                )
                await cleanup.execute(
                    delete(IdentityAuthenticationSession).where(
                        IdentityAuthenticationSession.user_id.in_(created_user_ids)
                    )
                )
                await cleanup.execute(
                    delete(IdentityUserProfile).where(
                        IdentityUserProfile.user_id.in_(created_user_ids)
                    )
                )
                await cleanup.execute(
                    delete(IdentityUser).where(IdentityUser.user_id.in_(created_user_ids))
                )
                await cleanup.execute(
                    delete(AuditLogEntry).where(
                        AuditLogEntry.actor_identifier.in_([email_a, email_b])
                    )
                )
            await cleanup.commit()
        await engine.dispose()
