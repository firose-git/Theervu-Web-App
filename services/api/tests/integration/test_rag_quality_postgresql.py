"""Live PostgreSQL RAG quality, Tamil/English retrieval, freshness, and abstention tests."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import delete

from theervu.core.app_config import application_settings
from theervu.core.database_connection import (
    create_database_engine,
    create_database_session_factory,
)
from theervu.modules.knowledge.models import KnowledgeChunk, KnowledgeSource
from theervu.modules.knowledge.pg_rag_service import retrieve_pg_approved_knowledge


@pytest.mark.asyncio
async def test_postgresql_rag_quality_freshness_and_abstention() -> None:
    """Verify bilingual RAG retrieval, expired/withdrawn exclusion, and safe abstention."""

    if application_settings.database_url is None:
        pytest.skip("DATABASE_URL is not configured.")

    engine = create_database_engine()
    assert engine is not None
    session_factory = create_database_session_factory(engine)

    suffix = uuid.uuid4().hex[:8]
    created_source_ids: list[uuid.UUID] = []

    try:
        async with session_factory() as session:
            # 1. Published, current source (English + Tamil chunks)
            active_id = uuid.uuid4()
            created_source_ids.append(active_id)
            session.add(
                KnowledgeSource(
                    knowledge_source_id=active_id,
                    jurisdiction_code="IN-TN",
                    source_title=f"National Consumer Helpline Test Fixture {suffix}",
                    source_url=f"https://consumerhelpline.gov.in/test-{suffix}",
                    publisher_name="Department of Consumer Affairs",
                    owner_reference="rag-eval",
                    reviewer_reference="rag-eval",
                    effective_date=date(2020, 7, 20),
                    last_checked_at=datetime.now(UTC),
                    review_by_date=datetime.now(UTC).date() + timedelta(days=90),
                    version_label="v1.0",
                    status="published",
                )
            )
            await session.flush()
            session.add(
                KnowledgeChunk(
                    knowledge_chunk_id=uuid.uuid4(),
                    knowledge_source_id=active_id,
                    category_code="refund_replacement",
                    jurisdiction_code="IN-TN",
                    locale="en",
                    excerpt_text=(
                        "Pre-litigation consumer grievance for undelivered or cancelled "
                        "ecommerce refund disputes via National Consumer Helpline 1915."
                    ),
                    keywords_text="refund cancelled ecommerce consumer helpline 1915",
                )
            )
            session.add(
                KnowledgeChunk(
                    knowledge_chunk_id=uuid.uuid4(),
                    knowledge_source_id=active_id,
                    category_code="refund_replacement",
                    jurisdiction_code="IN-TN",
                    locale="ta",
                    excerpt_text=(
                        "ரத்து செய்யப்பட்ட ஆர்டருக்கு பணம் திரும்பக் கிடைக்காதபோது "
                        "தேசிய நுகர்வோர் உதவி மையம் 1915 மூலம் புகார் அளிக்கலாம்."
                    ),
                    keywords_text="பணம் திரும்ப நுகர்வோர் புகார் 1915",
                )
            )

            # 2. Expired source (review_by_date in the past)
            expired_id = uuid.uuid4()
            created_source_ids.append(expired_id)
            session.add(
                KnowledgeSource(
                    knowledge_source_id=expired_id,
                    jurisdiction_code="IN-TN",
                    source_title=f"Expired Source {suffix}",
                    source_url=f"https://example.gov.in/expired-{suffix}",
                    publisher_name="Test Publisher",
                    owner_reference="rag-eval",
                    last_checked_at=datetime.now(UTC) - timedelta(days=400),
                    review_by_date=datetime.now(UTC).date() - timedelta(days=10),
                    version_label="v1.0",
                    status="published",
                )
            )
            await session.flush()
            session.add(
                KnowledgeChunk(
                    knowledge_chunk_id=uuid.uuid4(),
                    knowledge_source_id=expired_id,
                    category_code="expired_only_cat",
                    jurisdiction_code="IN-TN",
                    locale="en",
                    excerpt_text="Obsolete solar subsidy guideline that expired.",
                    keywords_text="obsolete solar subsidy guideline",
                )
            )

            # 3. Withdrawn source
            withdrawn_id = uuid.uuid4()
            created_source_ids.append(withdrawn_id)
            session.add(
                KnowledgeSource(
                    knowledge_source_id=withdrawn_id,
                    jurisdiction_code="IN-TN",
                    source_title=f"Withdrawn Source {suffix}",
                    source_url=f"https://example.gov.in/withdrawn-{suffix}",
                    publisher_name="Test Publisher",
                    owner_reference="rag-eval",
                    version_label="v1.0",
                    status="withdrawn",
                )
            )
            await session.flush()
            session.add(
                KnowledgeChunk(
                    knowledge_chunk_id=uuid.uuid4(),
                    knowledge_source_id=withdrawn_id,
                    category_code="withdrawn_only_cat",
                    jurisdiction_code="IN-TN",
                    locale="en",
                    excerpt_text="Withdrawn telecom tariff advisory.",
                    keywords_text="withdrawn telecom tariff advisory",
                )
            )
            await session.commit()

            # Eval 1: English query matches published source
            res_en = await retrieve_pg_approved_knowledge(
                session,
                query="ecommerce refund cancelled order",
                category_code="refund_replacement",
                jurisdiction_code="IN-TN",
                locale="en",
            )
            assert res_en.abstained is False
            assert len(res_en.applicable_sources) >= 1
            assert str(active_id) in {s.knowledge_source_id for s in res_en.applicable_sources}

            # Eval 2: Tamil query matches Tamil chunk
            res_ta = await retrieve_pg_approved_knowledge(
                session,
                query="பணம் திரும்ப நுகர்வோர் புகார்",
                category_code="refund_replacement",
                jurisdiction_code="IN-TN",
                locale="ta",
            )
            assert res_ta.abstained is False
            assert res_ta.applicable_sources[0].locale == "ta"

            # Eval 3: Mixed Tamil-English query
            res_mix = await retrieve_pg_approved_knowledge(
                session,
                query="refund பணம் திரும்ப 1915",
                category_code="refund_replacement",
                jurisdiction_code="IN-TN",
                locale="ta",
            )
            assert res_mix.abstained is False

            # Eval 4: Unrelated query without category abstains
            res_unrelated = await retrieve_pg_approved_knowledge(
                session,
                query="quantum astrophysics black hole",
                category_code=None,
                jurisdiction_code="IN-TN",
                locale="en",
            )
            assert res_unrelated.abstained is True
            assert res_unrelated.applicable_sources == []

            # Eval 5: Wrong jurisdiction abstains
            res_juris = await retrieve_pg_approved_knowledge(
                session,
                query="ecommerce refund helpline",
                category_code="refund_replacement",
                jurisdiction_code="IN-KA",
                locale="en",
            )
            assert res_juris.abstained is True

            # Eval 6: Expired source excluded
            res_exp = await retrieve_pg_approved_knowledge(
                session,
                query="obsolete solar subsidy guideline",
                category_code=None,
                jurisdiction_code="IN-TN",
                locale="en",
            )
            assert all(s.knowledge_source_id != str(expired_id) for s in res_exp.applicable_sources)

            # Eval 7: Withdrawn source excluded
            res_withdrawn = await retrieve_pg_approved_knowledge(
                session,
                query="withdrawn telecom tariff advisory",
                category_code=None,
                jurisdiction_code="IN-TN",
                locale="en",
            )
            assert all(
                s.knowledge_source_id != str(withdrawn_id)
                for s in res_withdrawn.applicable_sources
            )
    finally:
        async with session_factory() as cleanup:
            if created_source_ids:
                await cleanup.execute(
                    delete(KnowledgeChunk).where(
                        KnowledgeChunk.knowledge_source_id.in_(created_source_ids)
                    )
                )
                await cleanup.execute(
                    delete(KnowledgeSource).where(
                        KnowledgeSource.knowledge_source_id.in_(created_source_ids)
                    )
                )
                await cleanup.commit()
        await engine.dispose()
