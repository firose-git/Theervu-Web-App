"""Database models for RAG/LLM chatbot conversations, citations, and AI processing logs."""

import uuid
from typing import Any

from sqlalchemy import JSON, ForeignKey, Index, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from theervu.core.database_model_base import DatabaseModelBase
from theervu.core.database_model_mixins import TimestampMixin


class ChatConversation(TimestampMixin, DatabaseModelBase):
    """Represent a user's assistant conversation, optionally scoped to one owned case."""

    __tablename__ = "chat_conversations"
    __table_args__ = (Index("ix_chat_conversations_user_id", "owner_user_id"),)

    chat_conversation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("identity_users.user_id"),
        nullable=True,
    )
    case_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("case_records.case_id"),
        nullable=True,
    )
    locale: Mapped[str] = mapped_column(String(10), nullable=False, default="en")


class ChatMessage(TimestampMixin, DatabaseModelBase):
    """Store a user or assistant turn with explicit response mode transparency."""

    __tablename__ = "chat_messages"
    __table_args__ = (Index("ix_chat_messages_conversation_id", "chat_conversation_id"),)

    chat_message_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    chat_conversation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("chat_conversations.chat_conversation_id"),
        nullable=False,
    )
    sender_role: Mapped[str] = mapped_column(String(20), nullable=False)
    response_mode: Mapped[str] = mapped_column(String(40), nullable=False, default="faq")
    message_text: Mapped[str] = mapped_column(Text, nullable=False)


class ChatMessageSource(TimestampMixin, DatabaseModelBase):
    """Preserve official source citations attached to an assistant message."""

    __tablename__ = "chat_message_sources"
    __table_args__ = (Index("ix_chat_message_sources_message_id", "chat_message_id"),)

    chat_message_source_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    chat_message_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("chat_messages.chat_message_id"),
        nullable=False,
    )
    knowledge_source_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("knowledge_sources.knowledge_source_id"),
        nullable=True,
    )
    source_title: Mapped[str] = mapped_column(String(500), nullable=False)
    official_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    excerpt_text: Mapped[str] = mapped_column(Text, nullable=False)


class AiProcessingRecord(TimestampMixin, DatabaseModelBase):
    """Audit AI provider invocations and schema validation outcomes without storing secrets."""

    __tablename__ = "ai_processing_records"

    ai_processing_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    case_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("case_records.case_id"),
        nullable=True,
    )
    provider_name: Mapped[str] = mapped_column(String(80), nullable=False)
    task_type: Mapped[str] = mapped_column(String(80), nullable=False)
    validation_passed: Mapped[bool] = mapped_column(nullable=False)
    safe_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
