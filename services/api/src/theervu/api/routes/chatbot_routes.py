"""RAG-grounded & FAQ-aware chatbot routes with honest mode labelling and citations."""

from __future__ import annotations

import json
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select

from theervu.api.dependencies.auth_dependencies import (
    chat_rate_limiter,
    get_optional_user_claims,
    get_repository,
)
from theervu.api.routes.cases_routes import assert_case_owner
from theervu.core.local_repository import LocalRelationalRepository, utc_now_iso
from theervu.core.security import SessionClaims
from theervu.modules.cases.cases_repository import assert_pg_case_owner
from theervu.modules.chatbot.models import (
    AiProcessingRecord,
    ChatConversation,
    ChatMessage,
    ChatMessageSource,
)
from theervu.modules.evidence.evidence_repository import get_confirmed_pg_facts_map
from theervu.modules.knowledge.pg_rag_service import retrieve_pg_approved_knowledge
from theervu.modules.knowledge.rag_service import retrieve_approved_knowledge
from theervu.modules.resolution.llm_adapter import (
    ExternalHttpLlmAdapter,
    sanitize_untrusted_text,
)

chatbot_router = APIRouter(prefix="/chat", tags=["Chatbot"])

FAQ_REPLIES: list[tuple[tuple[str, ...], str, str]] = [
    (
        ("how does", "work", "theervu", "start", "எப்படி", "செயல்படு"),
        "THEERVU guides you step by step: describe your issue, upload supporting receipts or "
        "messages, confirm extracted facts, review source-backed routes, and prepare an editable "
        "complaint draft. You stay in control and submit externally yourself.",
        "THEERVU படிப்படியாக உதவுகிறது: பிரச்சினையை விளக்கி, ஆதாரங்களை இணைத்து, தகவல்களை "
        "உறுதிப்படுத்திய பின் அங்கீகரிக்கப்பட்ட வழிகாட்டுதலையும் புகார் வரைவையும் பெறலாம்.",
    ),
    (
        ("account", "login", "register", "password", "forgot", "கணக்கு", "கடவுச்சொல்"),
        "You can explore public pages without signing in. Create an account to save cases, "
        "upload private evidence, and return anytime. Use Forgot Password to reset access.",
        "பொதுப் பக்கங்களை கணக்கு இல்லாமலேயே பார்க்கலாம். வழக்குகளையும் ஆவணங்களையும் "
        "சேமிக்க கணக்கு தொடங்கி உள்நுழையவும்.",
    ),
    (
        ("privacy", "safe", "secure", "data", "தனியுரிமை", "பாதுகாப்பு"),
        "Cases and uploaded files are private to your account. Passwords use scrypt hashing, "
        "sessions use HttpOnly signed cookies, and THEERVU never submits complaints automatically.",
        "உங்கள் வழக்குகளும் ஆவணங்களும் உங்கள் கணக்கிற்கு மட்டுமே தனிப்பட்டவை. THEERVU தானாகப் புகார் சமர்ப்பிக்காது.",
    ),
]


class CreateConversationRequest(BaseModel):
    case_id: str | None = None
    locale: str = Field(default="en", pattern="^(en|ta)$")


class SendMessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=600)
    locale: str = Field(default="en", pattern="^(en|ta)$")
    case_id: str | None = None


def _match_faq(text: str, locale: str) -> str | None:
    lowered = text.lower()
    for keywords, en_reply, ta_reply in FAQ_REPLIES:
        if any(kw in lowered for kw in keywords):
            return ta_reply if locale == "ta" else en_reply
    return None


@chatbot_router.post("/conversations", status_code=201)
async def create_conversation(
    payload: CreateConversationRequest,
    request: Request,
    claims: SessionClaims | None = Depends(get_optional_user_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Create a chat conversation, validating case ownership if scoped to a case."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            scoped_uuid: uuid.UUID | None = None
            if payload.case_id:
                if claims is None:
                    raise HTTPException(status_code=401)
                record, _ = await assert_pg_case_owner(db_session, payload.case_id, claims)
                scoped_uuid = record.case_id
            owner_uuid: uuid.UUID | None = None
            if claims is not None and claims.role == "user":
                try:
                    owner_uuid = uuid.UUID(claims.subject_id)
                except ValueError:
                    owner_uuid = None
            conv_obj = ChatConversation(
                chat_conversation_id=uuid.uuid4(),
                owner_user_id=owner_uuid,
                case_id=scoped_uuid,
                locale=payload.locale,
            )
            db_session.add(conv_obj)
            await db_session.commit()
            return {
                "conversation_id": str(conv_obj.chat_conversation_id),
                "locale": payload.locale,
                "case_id": str(scoped_uuid) if scoped_uuid else None,
            }

    scoped_case_uuid: str | None = None
    if payload.case_id:
        if claims is None:
            raise HTTPException(status_code=401)
        owned = assert_case_owner(repo, payload.case_id, claims)
        scoped_case_uuid = owned["case_id"]

    conv_id = str(uuid.uuid4())
    now = utc_now_iso()
    repo.execute_write(
        """
        INSERT INTO chat_conversations (
            conversation_id, owner_user_id, case_id, locale, created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            conv_id,
            claims.subject_id if claims else None,
            scoped_case_uuid,
            payload.locale,
            now,
            now,
        ),
    )
    return {"conversation_id": conv_id, "locale": payload.locale, "case_id": scoped_case_uuid}


@chatbot_router.get("/conversations/{conversation_id}/messages")
async def list_messages(
    conversation_id: str,
    request: Request,
    claims: SessionClaims | None = Depends(get_optional_user_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Retrieve messages for a conversation enforcing owner isolation."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        try:
            conv_uuid = uuid.UUID(conversation_id)
        except ValueError as exc:
            raise HTTPException(status_code=404) from exc
        async with session_factory() as db_session:
            conv_obj = (
                await db_session.execute(
                    select(ChatConversation).where(
                        ChatConversation.chat_conversation_id == conv_uuid
                    )
                )
            ).scalar_one_or_none()
            if not conv_obj:
                raise HTTPException(status_code=404)
            if conv_obj.owner_user_id and (
                claims is None or claims.subject_id != str(conv_obj.owner_user_id)
            ):
                raise HTTPException(status_code=404)
            msg_rows = (
                await db_session.execute(
                    select(ChatMessage)
                    .where(ChatMessage.chat_conversation_id == conv_uuid)
                    .order_by(ChatMessage.created_at.asc())
                )
            ).scalars().all()
            messages: list[dict[str, Any]] = []
            for m in msg_rows:
                src_rows = (
                    await db_session.execute(
                        select(ChatMessageSource).where(
                            ChatMessageSource.chat_message_id == m.chat_message_id
                        )
                    )
                ).scalars().all()
                messages.append(
                    {
                        "id": str(m.chat_message_id),
                        "role": m.sender_role,
                        "mode": m.response_mode,
                        "text": m.message_text,
                        "citations": [
                            {
                                "source_id": (
                                    str(s.knowledge_source_id) if s.knowledge_source_id else None
                                ),
                                "title": s.source_title,
                                "official_url": s.official_url,
                                "excerpt": s.excerpt_text,
                            }
                            for s in src_rows
                        ],
                        "created_at": m.created_at.isoformat(),
                    }
                )
            return {"messages": messages}

    conv = repo.execute_one(
        "SELECT * FROM chat_conversations WHERE conversation_id = ?", (conversation_id,)
    )
    if not conv:
        raise HTTPException(status_code=404)
    if conv["owner_user_id"] and (claims is None or claims.subject_id != conv["owner_user_id"]):
        raise HTTPException(status_code=404)

    rows = repo.execute_query(
        "SELECT * FROM chat_messages WHERE conversation_id = ? ORDER BY created_at ASC",
        (conversation_id,),
    )
    messages = []
    for r in rows:
        messages.append(
            {
                "id": r["message_id"],
                "role": r["sender_role"],
                "mode": r["response_mode"],
                "text": r["message_text"],
                "citations": json.loads(r["citations_json"] or "[]"),
                "created_at": r["created_at"],
            }
        )
    return {"messages": messages}


@chatbot_router.post("/conversations/{conversation_id}/messages", status_code=201)
async def send_message(
    conversation_id: str,
    payload: SendMessageRequest,
    request: Request,
    claims: SessionClaims | None = Depends(get_optional_user_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Process a user question using FAQ, controlled RAG, optional case context, and LLM adapter."""

    rate_key = claims.subject_id if claims else (request.client.host if request.client else "anon")
    if not chat_rate_limiter.allow(f"chat:{rate_key}"):
        raise HTTPException(status_code=429)

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        try:
            conv_uuid = uuid.UUID(conversation_id)
        except ValueError as exc:
            raise HTTPException(status_code=404) from exc
        async with session_factory() as db_session:
            conv_obj = (
                await db_session.execute(
                    select(ChatConversation).where(
                        ChatConversation.chat_conversation_id == conv_uuid
                    )
                )
            ).scalar_one_or_none()
            if not conv_obj:
                raise HTTPException(status_code=404)
            if conv_obj.owner_user_id and (
                claims is None or claims.subject_id != str(conv_obj.owner_user_id)
            ):
                raise HTTPException(status_code=404)

            safe_user_msg = sanitize_untrusted_text(payload.message)
            user_msg_obj = ChatMessage(
                chat_message_id=uuid.uuid4(),
                chat_conversation_id=conv_uuid,
                sender_role="user",
                response_mode="user_input",
                message_text=payload.message.strip(),
            )
            db_session.add(user_msg_obj)
            await db_session.flush()

            pg_confirmed_facts: dict[str, str] | None = None
            pg_case_category: str | None = None
            case_uuid_ref: uuid.UUID | None = None
            case_ref = payload.case_id or (str(conv_obj.case_id) if conv_obj.case_id else None)
            if case_ref:
                if claims is None:
                    raise HTTPException(status_code=401)
                rec, _ = await assert_pg_case_owner(db_session, case_ref, claims)
                pg_case_category = str(rec.category or "")
                case_uuid_ref = rec.case_id
                pg_confirmed_facts = await get_confirmed_pg_facts_map(db_session, rec.case_id)

            rag = await retrieve_pg_approved_knowledge(
                db_session,
                query=safe_user_msg,
                category_code=pg_case_category,
                locale=payload.locale,
                limit=2,
            )
            faq_hit = _match_faq(safe_user_msg, payload.locale)
            pg_citations: list[dict[str, Any]] = []
            if faq_hit and rag.abstained and not pg_confirmed_facts:
                reply_text = faq_hit
                mode = "faq"
                provider_name = "faq"
            else:
                adapter = ExternalHttpLlmAdapter()
                generated = adapter.generate_grounded_reply(
                    question=safe_user_msg,
                    locale=payload.locale,
                    sources=rag.applicable_sources,
                    confirmed_facts=pg_confirmed_facts,
                )
                reply_text = generated.answer_text
                mode = generated.mode
                provider_name = generated.provider_name
                pg_citations = [
                    {
                        "source_id": s.knowledge_source_id,
                        "title": s.title,
                        "publisher": s.publisher,
                        "official_url": s.official_url,
                        "last_checked_at": s.last_checked_at,
                        "excerpt": s.excerpt,
                    }
                    for s in rag.applicable_sources
                ]

            assistant_msg_obj = ChatMessage(
                chat_message_id=uuid.uuid4(),
                chat_conversation_id=conv_uuid,
                sender_role="assistant",
                response_mode=mode,
                message_text=reply_text,
            )
            db_session.add(assistant_msg_obj)
            await db_session.flush()
            for cit in pg_citations:
                src_uuid: uuid.UUID | None = None
                try:
                    src_uuid = uuid.UUID(str(cit["source_id"]))
                except ValueError:
                    src_uuid = None
                db_session.add(
                    ChatMessageSource(
                        chat_message_source_id=uuid.uuid4(),
                        chat_message_id=assistant_msg_obj.chat_message_id,
                        knowledge_source_id=src_uuid,
                        source_title=str(cit["title"]),
                        official_url=str(cit["official_url"]),
                        excerpt_text=str(cit["excerpt"]),
                    )
                )
            db_session.add(
                AiProcessingRecord(
                    ai_processing_record_id=uuid.uuid4(),
                    case_id=case_uuid_ref,
                    provider_name=provider_name,
                    task_type="chat_reply",
                    validation_passed=True,
                    safe_metadata={"mode": mode, "rag_sources": len(pg_citations)},
                )
            )
            await db_session.commit()
            await db_session.refresh(user_msg_obj)
            await db_session.refresh(assistant_msg_obj)
            return {
                "user_message": {
                    "id": str(user_msg_obj.chat_message_id),
                    "role": "user",
                    "text": payload.message.strip(),
                    "created_at": user_msg_obj.created_at.isoformat(),
                },
                "assistant_message": {
                    "id": str(assistant_msg_obj.chat_message_id),
                    "role": "assistant",
                    "mode": mode,
                    "text": reply_text,
                    "citations": pg_citations,
                    "rag_sources_count": len(pg_citations),
                    "rag_abstained": rag.abstained,
                    "created_at": assistant_msg_obj.created_at.isoformat(),
                },
            }

    conv = repo.execute_one(
        "SELECT * FROM chat_conversations WHERE conversation_id = ?", (conversation_id,)
    )
    if not conv:
        raise HTTPException(status_code=404)
    if conv["owner_user_id"] and (claims is None or claims.subject_id != conv["owner_user_id"]):
        raise HTTPException(status_code=404)

    safe_user_msg = sanitize_untrusted_text(payload.message)
    now = utc_now_iso()
    user_msg_id = str(uuid.uuid4())
    repo.execute_write(
        """
        INSERT INTO chat_messages (
            message_id, conversation_id, sender_role, response_mode,
            message_text, citations_json, created_at
        ) VALUES (?, ?, 'user', 'user_input', ?, '[]', ?)
        """,
        (user_msg_id, conversation_id, payload.message.strip(), now),
    )

    confirmed_facts: dict[str, str] | None = None
    case_category: str | None = None
    case_ref = payload.case_id or conv.get("case_id")
    if case_ref:
        if claims is None:
            raise HTTPException(status_code=401)
        owned_case = assert_case_owner(repo, str(case_ref), claims)
        case_category = str(owned_case["category_code"])
        fact_rows = repo.execute_query(
            """
            SELECT fact_type, confirmed_value FROM extracted_facts
            WHERE case_id = ? AND status = 'confirmed' AND confirmed_value IS NOT NULL
            """,
            (owned_case["case_id"],),
        )
        confirmed_facts = {str(f["fact_type"]): str(f["confirmed_value"]) for f in fact_rows}

    rag = retrieve_approved_knowledge(
        repo,
        query=safe_user_msg,
        category_code=case_category,
        locale=payload.locale,
        limit=2,
    )

    faq_hit = _match_faq(safe_user_msg, payload.locale)
    citations: list[dict[str, Any]] = []

    if faq_hit and rag.abstained and not confirmed_facts:
        reply_text = faq_hit
        mode = "faq"
    else:
        adapter = ExternalHttpLlmAdapter()
        generated = adapter.generate_grounded_reply(
            question=safe_user_msg,
            locale=payload.locale,
            sources=rag.applicable_sources,
            confirmed_facts=confirmed_facts,
        )
        reply_text = generated.answer_text
        mode = generated.mode
        citations = [
            {
                "source_id": s.knowledge_source_id,
                "title": s.title,
                "publisher": s.publisher,
                "official_url": s.official_url,
                "last_checked_at": s.last_checked_at,
                "excerpt": s.excerpt,
            }
            for s in rag.applicable_sources
        ]

    assistant_msg_id = str(uuid.uuid4())
    reply_time = utc_now_iso()
    repo.execute_write(
        """
        INSERT INTO chat_messages (
            message_id, conversation_id, sender_role, response_mode,
            message_text, citations_json, created_at
        ) VALUES (?, ?, 'assistant', ?, ?, ?, ?)
        """,
        (
            assistant_msg_id,
            conversation_id,
            mode,
            reply_text,
            json.dumps(citations),
            reply_time,
        ),
    )
    repo.execute_write(
        "UPDATE chat_conversations SET updated_at = ? WHERE conversation_id = ?",
        (reply_time, conversation_id),
    )

    return {
        "user_message": {
            "id": user_msg_id,
            "role": "user",
            "text": payload.message.strip(),
            "created_at": now,
        },
        "assistant_message": {
            "id": assistant_msg_id,
            "role": "assistant",
            "mode": mode,
            "text": reply_text,
            "citations": citations,
            "rag_sources_count": len(citations),
            "rag_abstained": rag.abstained,
            "created_at": reply_time,
        },
    }
