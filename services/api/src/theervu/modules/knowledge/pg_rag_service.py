"""Async PostgreSQL RAG retrieval and deterministic rule evaluation."""

from __future__ import annotations

import re
import uuid
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from theervu.modules.classification.models import IssueCategory
from theervu.modules.knowledge.models import (
    KnowledgeChunk,
    KnowledgeRule,
    KnowledgeSource,
)
from theervu.modules.knowledge.rag_service import (
    RagRetrievalResult,
    RetrievedSourceExcerpt,
)
from theervu.modules.resolution.rules_engine import RuleEvaluationResult

_STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "from",
    "that",
    "this",
    "not",
    "have",
    "has",
    "about",
    "what",
    "how",
    "can",
    "need",
    "help",
}


def _tokenize(text: str) -> set[str]:
    return {
        tok
        for tok in re.split(r"[^\w\u0B80-\u0BFF]+", text.lower())
        if len(tok) >= 2 and tok not in _STOPWORDS
    }


async def retrieve_pg_approved_knowledge(
    session: AsyncSession,
    *,
    query: str,
    category_code: str | None = None,
    jurisdiction_code: str = "IN-TN",
    locale: str = "en",
    limit: int = 3,
) -> RagRetrievalResult:
    """Retrieve only published, non-expired knowledge chunks from PostgreSQL."""

    stmt = (
        select(KnowledgeChunk, KnowledgeSource)
        .join(
            KnowledgeSource,
            KnowledgeChunk.knowledge_source_id == KnowledgeSource.knowledge_source_id,
        )
        .where(
            KnowledgeSource.status.in_(("published", "approved", "verified")),
            KnowledgeChunk.jurisdiction_code == jurisdiction_code,
        )
    )
    if category_code:
        stmt = stmt.where(KnowledgeChunk.category_code == category_code)
    rows = (await session.execute(stmt)).all()
    if not rows and category_code:
        rows = (
            await session.execute(
                select(KnowledgeChunk, KnowledgeSource)
                .join(
                    KnowledgeSource,
                    KnowledgeChunk.knowledge_source_id == KnowledgeSource.knowledge_source_id,
                )
                .where(
                    KnowledgeSource.status.in_(("published", "approved", "verified")),
                    KnowledgeChunk.jurisdiction_code == jurisdiction_code,
                )
            )
        ).all()

    today = datetime.now(UTC).date()
    query_tokens = _tokenize(query)
    scored: list[tuple[float, RetrievedSourceExcerpt]] = []

    for chunk, source in rows:
        if source.review_by_date is not None and source.review_by_date < today:
            continue
        haystack = _tokenize(f"{source.source_title} {chunk.keywords_text} {chunk.excerpt_text}")
        overlap = len(query_tokens & haystack) if query_tokens else 0
        locale_bonus = 0.25 if chunk.locale == locale else 0.0
        score = overlap + locale_bonus
        if overlap == 0 and category_code is None:
            continue
        scored.append(
            (
                score,
                RetrievedSourceExcerpt(
                    knowledge_source_id=str(source.knowledge_source_id),
                    source_key=source.source_url,
                    version=source.version_label,
                    title=source.source_title,
                    publisher=source.publisher_name,
                    official_url=source.source_url,
                    jurisdiction_code=source.jurisdiction_code,
                    effective_date=(
                        source.effective_date.isoformat() if source.effective_date else None
                    ),
                    last_checked_at=(
                        source.last_checked_at.isoformat() if source.last_checked_at else None
                    ),
                    excerpt=chunk.excerpt_text,
                    locale=chunk.locale,
                    score=round(score, 2),
                ),
            )
        )

    scored.sort(key=lambda pair: pair[0], reverse=True)
    top_sources = [src for _, src in scored[:limit]]

    if not top_sources:
        return RagRetrievalResult(
            query_summary=query[:120],
            applicable_sources=[],
            abstained=True,
            abstain_reason=(
                "THEERVU could not find sufficient verified information to provide a "
                "reliable resolution route."
            ),
        )

    return RagRetrievalResult(
        query_summary=query[:120],
        applicable_sources=top_sources,
        abstained=False,
        abstain_reason=None,
    )


async def evaluate_pg_resolution_rules(
    session: AsyncSession,
    *,
    category_code: str,
    confirmed_facts: dict[str, str],
    uploaded_filenames: list[str],
    locale: str = "en",
) -> tuple[RuleEvaluationResult, uuid.UUID | None]:
    """Evaluate active PostgreSQL deterministic rules using confirmed facts only."""

    stmt = (
        select(KnowledgeRule)
        .join(
            IssueCategory,
            KnowledgeRule.issue_category_id == IssueCategory.issue_category_id,
        )
        .where(
            IssueCategory.category_code == category_code,
            KnowledgeRule.status.in_(("published", "approved")),
        )
        .order_by(KnowledgeRule.version_number.desc())
    )
    rules = (await session.execute(stmt)).scalars().all()
    today = date.today()
    selected: KnowledgeRule | None = None
    for rule in rules:
        if rule.effective_until is None or rule.effective_until >= today:
            selected = rule
            break

    limitations = (
        "THEERVU provides procedural guidance only and never submits complaints "
        "automatically or guarantees an outcome."
        if locale == "en"
        else "THEERVU தயாரிப்பு மற்றும் சரிபார்க்கப்பட்ட வழிமுறைகளை மட்டுமே வழங்குகிறது. "
        "முடிவுகளுக்கு உத்தரவாதம் அளிக்காது மற்றும் தானாக புகார் சமர்ப்பிக்காது."
    )

    if selected is None:
        return (
            RuleEvaluationResult(
                matched=False,
                rule_key="none",
                rule_version=0,
                route_name=(
                    "No approved rule matched this category yet."
                    if locale == "en"
                    else "இந்தப் பிரிவுக்கு அங்கீகரிக்கப்பட்ட விதி இன்னும் இல்லை."
                ),
                official_url="https://consumerhelpline.gov.in",
                why_it_applies="No published PostgreSQL rule matched this category yet.",
                supporting_facts=sorted(confirmed_facts.keys()),
                missing_information=[],
                evidence_checklist={
                    "recommended": [
                        "Purchase invoice or receipt",
                        "Payment proof",
                        "Written communication with seller/provider",
                    ],
                    "uploaded": uploaded_filenames,
                },
                next_steps=[
                    "Gather your receipts and written correspondence.",
                    "Confirm extracted facts before preparing your complaint.",
                ],
                limitations_note=limitations,
            ),
            None,
        )

    defn: dict[str, Any] = dict(selected.rule_definition or {})
    required_facts = [str(f) for f in defn.get("required_facts", [])]
    missing = [f for f in required_facts if not confirmed_facts.get(f)]
    recommended = [str(item) for item in defn.get("recommended_evidence", [])]
    next_steps = [str(item) for item in defn.get("next_steps", [])]
    return (
        RuleEvaluationResult(
            matched=len(missing) == 0,
            rule_key=selected.rule_key,
            rule_version=selected.version_number,
            route_name=str(defn.get("route_name") or selected.rule_key),
            official_url=str(defn.get("official_url") or "https://consumerhelpline.gov.in"),
            why_it_applies=str(
                defn.get("title") or f"Matched published rule {selected.rule_key}."
            ),
            supporting_facts=[f for f in required_facts if confirmed_facts.get(f)],
            missing_information=missing,
            evidence_checklist={
                "recommended": recommended,
                "uploaded": uploaded_filenames,
            },
            next_steps=next_steps,
            limitations_note=limitations,
        ),
        selected.knowledge_rule_id,
    )
