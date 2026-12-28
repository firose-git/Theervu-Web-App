"""Import verified Tamil Nadu / India official consumer knowledge into PostgreSQL."""

from __future__ import annotations

import asyncio
import json
import sys
import uuid
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "api" / "src"))

from sqlalchemy import select
from theervu.core.database_connection import (
    create_database_engine,
    create_database_session_factory,
)
from theervu.modules.classification.models import IssueCategory
from theervu.modules.knowledge.models import (
    AuthorityDirectoryEntry,
    KnowledgeChunk,
    KnowledgeRule,
    KnowledgeRuleSource,
    KnowledgeSource,
    KnowledgeSourceReview,
    KnowledgeSourceVersion,
)

CATEGORIES = [
    ("non_delivery", "Product not delivered", "பொருள் டெலிவரி ஆகவில்லை"),
    ("refund_replacement", "Refund or replacement", "பணம் திரும்பப் பெறுதல் / மாற்றீடு"),
    ("defective_product", "Defective product", "பழுதான பொருள்"),
    ("warranty_repairs", "Warranty and repairs", "உத்தரவாதம் மற்றும் பழுது"),
    ("billing_overcharge", "Billing or overcharging", "கட்டணம் / அதிக பில்லிங் பிரச்சினை"),
    ("service_quality", "Service quality issue", "சேவை தரப் பிரச்சினை"),
]

AUTHORITIES = [
    (
        "IN-TN",
        "National Consumer Helpline (NCH 1915)",
        "Pre-litigation portal, toll-free 1915 / 1800-11-4000, WhatsApp +91-8800001915",
        "https://consumerhelpline.gov.in",
    ),
    (
        "IN-TN",
        "e-Jagriti Consumer Commission Portal",
        "Online District/State/National Consumer Commission e-filing",
        "https://e-jagriti.gov.in",
    ),
    (
        "IN-TN",
        "Tamil Nadu Civil Supplies & Consumer Protection Department (TNePDS)",
        "PDS & Consumer Protection Helplines 1967 / 1800-425-5901",
        "https://www.tnpds.gov.in",
    ),
    (
        "IN-TN",
        "Mudhalvarin Mugavari (Tamil Nadu CM Helpline 1100)",
        "State civic & public grievance portal, toll-free 1100",
        "https://cmhelpline.tnega.org",
    ),
]

VERIFIED_SOURCES = [
    {
        "title": "National Consumer Helpline (NCH 1915) — Pre-Litigation Grievance Redressal",
        "publisher": "Department of Consumer Affairs, Government of India",
        "url": "https://consumerhelpline.gov.in",
        "category": "refund_replacement",
        "en": (
            "Consumers in India can register pre-litigation complaints for refund delays, "
            "non-delivery, defective products, or service issues via National Consumer Helpline "
            "(consumerhelpline.gov.in or toll-free 1915 / 1800-11-4000) after contacting the seller."
        ),
        "ta": (
            "பொருள் டெலிவரி ஆகாதது, பணம் திரும்பக் கிடைக்காதது, பழுதான பொருள் அல்லது சேவை "
            "குறைபாடுகளுக்கு விற்பனையாளரைத் தொடர்பு கொண்ட பிறகு தேசிய நுகர்வோர் உதவி மையம் "
            "(consumerhelpline.gov.in அல்லது 1915) வழியாகப் புகார் பதிவு செய்யலாம்."
        ),
        "keywords_en": "refund delivery defective warranty NCH 1915 pre-litigation helpline",
        "keywords_ta": "நுகர்வோர் புகார் பணம் திரும்ப டெலிவரி உத்தரவாதம் 1915",
    },
    {
        "title": "e-Jagriti — Consumer Disputes Redressal Commission Online Filing",
        "publisher": "Department of Consumer Affairs, Government of India",
        "url": "https://e-jagriti.gov.in",
        "category": "defective_product",
        "en": (
            "Consumers can file formal complaints online before District, State, or National "
            "Consumer Disputes Redressal Commissions on e-jagriti.gov.in with invoices, payment "
            "proof, written correspondence, and defect evidence."
        ),
        "ta": (
            "நுகர்வோர் ஆணையங்களில் (மாவட்ட / மாநில / தேசிய) ரசீது, பணம் செலுத்திய ஆதாரம் "
            "மற்றும் புகார் ஆவணங்களுடன் e-jagriti.gov.in வழியாக ஆன்லைனில் புகார் தாக்கல் செய்யலாம்."
        ),
        "keywords_en": "e-jagriti consumer commission formal complaint defective product invoice",
        "keywords_ta": "மாவட்ட நுகர்வோர் ஆணையம் e-jagriti புகார் ரசீது ஆதாரம்",
    },
    {
        "title": "Tamil Nadu Civil Supplies & Consumer Protection / TNePDS Helpline",
        "publisher": "Government of Tamil Nadu",
        "url": "https://www.tnpds.gov.in",
        "category": "service_quality",
        "en": (
            "Tamil Nadu residents can report Public Distribution System and state consumer "
            "service grievances via tnpds.gov.in, toll-free 1967 / 1800-425-5901, or Mudhalvarin "
            "Mugavari helpline 1100."
        ),
        "ta": (
            "தமிழ்நாடு பொது விநியோகத் திட்டம் மற்றும் நுகர்வோர் சேவை புகார்களுக்கு "
            "tnpds.gov.in, இலவச எண் 1967 / 1800-425-5901 அல்லது முதல்வரின் முகவரி 1100 ஐத் "
            "தொடர்பு கொள்ளலாம்."
        ),
        "keywords_en": "tamil nadu consumer protection tnpds 1967 mudhalvarin mugavari 1100",
        "keywords_ta": "தமிழ்நாடு நுகர்வோர் 1967 முதல்வரின் முகவரி 1100 புகார்",
    },
    {
        "title": "Department of Consumer Affairs — E-Commerce & Consumer Grievance Guidance",
        "publisher": "Ministry of Consumer Affairs, Food & Public Distribution",
        "url": "https://consumeraffairs.gov.in",
        "category": "non_delivery",
        "en": (
            "E-commerce platforms must display grievance officer details and issue a complaint "
            "acknowledgement number for undelivered, late, or cancelled prepaid orders."
        ),
        "ta": (
            "இணையவழி விற்பனையாளர்கள் புகார் அதிகாரி விவரங்களை வெளியிட்டு, தாமதமான அல்லது "
            "டெலிவரி ஆகாத ஆர்டர்களுக்குப் புகார் ஒப்புதல் எண் வழங்க வேண்டும்."
        ),
        "keywords_en": "ecommerce non delivery grievance officer acknowledgement refund cancellation",
        "keywords_ta": "ஆன்லைன் ஆர்டர் டெலிவரி ஆகவில்லை புகார் அதிகாரி பணம் திரும்ப",
    },
]


async def import_knowledge() -> None:
    engine = create_database_engine()
    if engine is None:
        raise RuntimeError("DATABASE_URL is not configured.")
    session_factory = create_database_session_factory(engine)
    now = datetime.now(UTC)
    review_by = now.date() + timedelta(days=180)
    counts = {"categories": 0, "authorities": 0, "sources": 0, "rules": 0}

    try:
        async with session_factory() as session:
            cat_map: dict[str, uuid.UUID] = {}
            for code, name_en, name_ta in CATEGORIES:
                cat = (
                    await session.execute(
                        select(IssueCategory).where(
                            IssueCategory.jurisdiction_code == "IN-TN",
                            IssueCategory.category_code == code,
                        )
                    )
                ).scalar_one_or_none()
                if cat is None:
                    cat = IssueCategory(
                        issue_category_id=uuid.uuid4(),
                        jurisdiction_code="IN-TN",
                        category_code=code,
                        category_name_en=name_en,
                        category_name_ta=name_ta,
                        is_active=True,
                    )
                    session.add(cat)
                    await session.flush()
                    counts["categories"] += 1
                cat_map[code] = cat.issue_category_id

            for jur, name, channel, url in AUTHORITIES:
                existing_auth = (
                    await session.execute(
                        select(AuthorityDirectoryEntry).where(
                            AuthorityDirectoryEntry.authority_name == name
                        )
                    )
                ).scalar_one_or_none()
                if existing_auth is None:
                    session.add(
                        AuthorityDirectoryEntry(
                            authority_directory_entry_id=uuid.uuid4(),
                            jurisdiction_code=jur,
                            authority_name=name,
                            authority_channel=channel,
                            official_url=url,
                            status="published",
                        )
                    )
                    counts["authorities"] += 1

            src_map: dict[str, uuid.UUID] = {}
            for item in VERIFIED_SOURCES:
                existing_src = (
                    await session.execute(
                        select(KnowledgeSource).where(
                            KnowledgeSource.source_url == item["url"],
                            KnowledgeSource.version_label == "v1.0",
                        )
                    )
                ).scalar_one_or_none()
                if existing_src is None:
                    src = KnowledgeSource(
                        knowledge_source_id=uuid.uuid4(),
                        jurisdiction_code="IN-TN",
                        source_title=item["title"],
                        source_url=item["url"],
                        publisher_name=item["publisher"],
                        owner_reference="knowledge-verification-2026-12-28",
                        reviewer_reference="verified-official-web",
                        effective_date=date(2020, 7, 20),
                        last_checked_at=now,
                        review_by_date=review_by,
                        version_label="v1.0",
                        status="published",
                    )
                    session.add(src)
                    await session.flush()
                    for locale, body, kw in (
                        ("en", item["en"], item["keywords_en"]),
                        ("ta", item["ta"], item["keywords_ta"]),
                    ):
                        session.add(
                            KnowledgeSourceVersion(
                                knowledge_source_version_id=uuid.uuid4(),
                                knowledge_source_id=src.knowledge_source_id,
                                version_label="v1.0",
                                locale=locale,
                                content_body=body,
                                status="published",
                            )
                        )
                        session.add(
                            KnowledgeChunk(
                                knowledge_chunk_id=uuid.uuid4(),
                                knowledge_source_id=src.knowledge_source_id,
                                category_code=item["category"],
                                jurisdiction_code="IN-TN",
                                locale=locale,
                                excerpt_text=body,
                                keywords_text=kw,
                            )
                        )
                    session.add(
                        KnowledgeSourceReview(
                            knowledge_source_review_id=uuid.uuid4(),
                            knowledge_source_id=src.knowledge_source_id,
                            reviewer_actor="verified-official-web",
                            decision="published",
                            review_notes="Verified official Government of India / Tamil Nadu portal.",
                        )
                    )
                    src_map[item["category"]] = src.knowledge_source_id
                    counts["sources"] += 1
                else:
                    src_map[item["category"]] = existing_src.knowledge_source_id

            # Deterministic rules for each verified category
            rule_specs = [
                (
                    "tn_refund_nch_v1",
                    "refund_replacement",
                    "Refund / Replacement Route (NCH 1915)",
                    "Seller Grievance Desk -> National Consumer Helpline (1915)",
                    "https://consumerhelpline.gov.in",
                ),
                (
                    "tn_non_delivery_v1",
                    "non_delivery",
                    "Non-Delivery E-Commerce Route",
                    "Platform Grievance Officer -> National Consumer Helpline (1915)",
                    "https://consumerhelpline.gov.in",
                ),
                (
                    "tn_defective_ejagriti_v1",
                    "defective_product",
                    "Defective Product Commission Route",
                    "Brand Escalation -> NCH (1915) / e-Jagriti Commission",
                    "https://e-jagriti.gov.in",
                ),
                (
                    "tn_service_quality_v1",
                    "service_quality",
                    "Service Quality / TN Civic Route",
                    "Provider Desk -> NCH (1915) / TN Helpline (1967 / 1100)",
                    "https://www.tnpds.gov.in",
                ),
            ]
            for rkey, cat_code, title, route_name, url in rule_specs:
                existing_rule = (
                    await session.execute(
                        select(KnowledgeRule).where(KnowledgeRule.rule_key == rkey)
                    )
                ).scalar_one_or_none()
                if existing_rule is None:
                    rule = KnowledgeRule(
                        knowledge_rule_id=uuid.uuid4(),
                        issue_category_id=cat_map[cat_code],
                        rule_key=rkey,
                        jurisdiction_code="IN-TN",
                        version_number=1,
                        effective_from=date(2026, 1, 1),
                        status="published",
                        rule_definition={
                            "title": title,
                            "route_name": route_name,
                            "official_url": url,
                            "required_facts": ["seller_or_brand", "amount"],
                            "recommended_evidence": [
                                "Purchase invoice or order confirmation",
                                "Payment proof / bank statement",
                                "Written communication with seller or provider",
                            ],
                            "next_steps": [
                                "Keep your order reference, receipt, and seller replies ready.",
                                "Submit your grievance via the official portal or helpline yourself.",
                            ],
                        },
                    )
                    session.add(rule)
                    await session.flush()
                    if cat_code in src_map:
                        session.add(
                            KnowledgeRuleSource(
                                knowledge_rule_source_id=uuid.uuid4(),
                                knowledge_rule_id=rule.knowledge_rule_id,
                                knowledge_source_id=src_map[cat_code],
                            )
                        )
                    counts["rules"] += 1

            await session.commit()
    finally:
        await engine.dispose()

    print("VERIFIED_KNOWLEDGE_IMPORT:", json.dumps(counts))


if __name__ == "__main__":
    asyncio.run(import_knowledge())
