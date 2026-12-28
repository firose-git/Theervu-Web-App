"""Controlled RAG retrieval from reviewed, current, jurisdiction-scoped knowledge sources."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from theervu.core.local_repository import LocalRelationalRepository


@dataclass(frozen=True)
class RetrievedSourceExcerpt:
    """An approved, non-expired knowledge passage with full citation provenance."""

    knowledge_source_id: str
    source_key: str
    version: str
    title: str
    publisher: str
    official_url: str
    jurisdiction_code: str
    effective_date: str | None
    last_checked_at: str | None
    excerpt: str
    locale: str
    score: float


@dataclass(frozen=True)
class RagRetrievalResult:
    """Structured RAG retrieval output supporting abstention when coverage is absent."""

    query_summary: str
    applicable_sources: list[RetrievedSourceExcerpt]
    abstained: bool
    abstain_reason: str | None


def _tokenize(text: str) -> set[str]:
    return {tok for tok in re.findall(r"[\w\u0B80-\u0BFF]{2,}", text.lower())}


def retrieve_approved_knowledge(
    repo: LocalRelationalRepository,
    *,
    query: str,
    category_code: str | None = None,
    jurisdiction_code: str = "IN-TN",
    locale: str = "en",
    limit: int = 3,
) -> RagRetrievalResult:
    """Search published, non-expired knowledge chunks filtered by jurisdiction and status."""

    today = date.today().isoformat()
    rows = repo.execute_query(
        """
        SELECT
            ks.source_id,
            ks.source_key,
            ks.version_label,
            ks.title,
            ks.publisher,
            ks.official_url,
            ks.jurisdiction_code,
            ks.category_code,
            ks.effective_date,
            ks.last_checked_at,
            ks.review_by_date,
            kc.locale,
            kc.excerpt_text,
            kc.keywords_text
        FROM knowledge_chunks kc
        JOIN knowledge_sources ks ON ks.source_id = kc.source_id
        WHERE ks.status IN ('published', 'approved', 'verified')
          AND (ks.jurisdiction_code = ? OR ks.jurisdiction_code = 'IN')
          AND (ks.review_by_date IS NULL OR ks.review_by_date >= ?)
        """,
        (jurisdiction_code, today),
    )

    q_tokens = _tokenize(query)
    scored: list[RetrievedSourceExcerpt] = []

    for row in rows:
        doc_tokens = _tokenize(
            f"{row['title']} {row['excerpt_text']} {row['keywords_text']} {row['category_code']}"
        )
        overlap = len(q_tokens & doc_tokens)
        score = float(overlap)
        if category_code and row["category_code"] == category_code:
            score += 2.5
        if row["locale"] == locale:
            score += 1.5
        if score <= 0 and category_code is None:
            continue
        if overlap == 0 and (not category_code or row["category_code"] != category_code):
            continue

        scored.append(
            RetrievedSourceExcerpt(
                knowledge_source_id=str(row["source_id"]),
                source_key=str(row["source_key"]),
                version=str(row["version_label"]),
                title=str(row["title"]),
                publisher=str(row["publisher"]),
                official_url=str(row["official_url"]),
                jurisdiction_code=str(row["jurisdiction_code"]),
                effective_date=row["effective_date"],
                last_checked_at=row["last_checked_at"],
                excerpt=str(row["excerpt_text"]),
                locale=str(row["locale"]),
                score=round(score, 2),
            )
        )

    scored.sort(key=lambda item: item.score, reverse=True)
    top = scored[:limit]

    if not top:
        return RagRetrievalResult(
            query_summary=query[:160],
            applicable_sources=[],
            abstained=True,
            abstain_reason=(
                "Insufficient verified sources found for this topic in the approved repository."
            ),
        )

    return RagRetrievalResult(
        query_summary=query[:160],
        applicable_sources=top,
        abstained=False,
        abstain_reason=None,
    )
