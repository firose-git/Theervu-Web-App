"""Relational SQLite persistence & curated knowledge seed for THEERVU API."""

from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""

    return datetime.now(UTC).isoformat()


def utc_future_iso(days: int = 0, minutes: int = 0) -> str:
    """Return future UTC timestamp in ISO-8601 format."""

    return (datetime.now(UTC) + timedelta(days=days, minutes=minutes)).isoformat()


DEFAULT_CATEGORIES: list[dict[str, Any]] = [
    {
        "category_code": "non_delivery",
        "name_en": "Product not delivered",
        "name_ta": "பொருள் டெலிவரி ஆகவில்லை",
        "description": "Paid orders delayed, missing, or marked delivered without arrival.",
    },
    {
        "category_code": "refund_replacement",
        "name_en": "Refund or replacement",
        "name_ta": "பணம் திரும்பப் பெறுதல் / மாற்றீடு",
        "description": "Delayed refunds, return pickups, or cancellation disputes.",
    },
    {
        "category_code": "defective_product",
        "name_en": "Defective product",
        "name_ta": "பழுதான பொருள்",
        "description": "Damaged, faulty, counterfeit, or not-as-described products.",
    },
    {
        "category_code": "warranty_repairs",
        "name_en": "Warranty and repairs",
        "name_ta": "உத்தரவாதம் மற்றும் பழுது",
        "description": "Refused warranty claims, repeated failures, or poor after-sales service.",
    },
    {
        "category_code": "billing_overcharge",
        "name_en": "Billing or overcharging",
        "name_ta": "கட்டணம் / அதிக பில்லிங் பிரச்சினை",
        "description": "Unexpected charges, duplicate payments, or wrong billing amounts.",
    },
    {
        "category_code": "service_quality",
        "name_en": "Service quality issue",
        "name_ta": "சேவை தரப் பிரச்சினை",
        "description": "Incomplete, delayed, or deficient consumer services.",
    },
]

DEFAULT_AUTHORITIES: list[dict[str, str]] = [
    {
        "authority_code": "nch",
        "jurisdiction_code": "IN-TN",
        "authority_name": "National Consumer Helpline (NCH 1915)",
        "authority_channel": "Pre-litigation portal, toll-free 1915, WhatsApp & UMANG",
        "official_url": "https://consumerhelpline.gov.in",
        "status": "published",
    },
    {
        "authority_code": "ejagriti",
        "jurisdiction_code": "IN-TN",
        "authority_name": "e-Jagriti Consumer Commission Portal",
        "authority_channel": "Formal District/State/National Consumer Commission e-filing",
        "official_url": "https://e-jagriti.gov.in",
        "status": "published",
    },
    {
        "authority_code": "tn_consumer",
        "jurisdiction_code": "IN-TN",
        "authority_name": "Tamil Nadu Civil Supplies and Consumer Protection Department",
        "authority_channel": "State consumer protection guidance and district commissions",
        "official_url": "https://www.consumer.tn.gov.in/",
        "status": "published",
    },
    {
        "authority_code": "mudhalvarin_mugavari",
        "jurisdiction_code": "IN-TN",
        "authority_name": "Mudhalvarin Mugavari (CM Helpline 1100)",
        "authority_channel": "Tamil Nadu public service and civic grievance portal",
        "official_url": "https://cmhelpline.tnega.org/",
        "status": "published",
    },
]

DEFAULT_SOURCES: list[dict[str, Any]] = [
    {
        "source_key": "cpa-2019-nch",
        "title": "National Consumer Helpline (NCH) — Pre-Litigation Grievance Guidance",
        "publisher": "Department of Consumer Affairs, Government of India",
        "official_url": "https://consumerhelpline.gov.in",
        "jurisdiction_code": "IN-TN",
        "category_code": "refund_replacement",
        "version_label": "v1.0",
        "status": "published",
        "chunks": [
            (
                "en",
                "For consumer purchase, refund, non-delivery, defective goods, or warranty "
                "disputes after contacting the seller, consumers in India can register a "
                "pre-litigation grievance with the National Consumer Helpline (NCH) via portal "
                "or toll-free 1915 using order details, payment proof, and seller replies.",
                "refund delivery defective warranty NCH 1915 pre-litigation consumer helpline",
            ),
            (
                "ta",
                "பொருள் டெலிவரி ஆகாதது, பணம் திரும்பக் கிடைக்காதது, பழுதான பொருள் அல்லது "
                "உத்தரவாதப் பிரச்சினைகளுக்கு முதலில் விற்பனையாளரைத் தொடர்பு கொண்ட பிறகு "
                "தேசிய நுகர்வோர் உதவி மையம் (NCH 1915) மூலம் புகார் பதிவு செய்யலாம்.",
                "நுகர்வோர் புகார் பணம் டெலிவரி உத்தரவாதம் NCH 1915",
            ),
        ],
    },
    {
        "source_key": "ecomm-rules-2020",
        "title": "Consumer Protection (E-Commerce) Rules, 2020 — Seller & Refund Obligations",
        "publisher": "Ministry of Consumer Affairs, Food & Public Distribution",
        "official_url": "https://consumeraffairs.gov.in/pages/nch",
        "jurisdiction_code": "IN-TN",
        "category_code": "non_delivery",
        "version_label": "v1.0",
        "status": "published",
        "chunks": [
            (
                "en",
                "E-commerce entities and sellers must provide grievance officer contact details, "
                "issue a ticket/acknowledgement reference, and avoid unfair refusal of refunds "
                "for defective, late, or undelivered prepaid orders.",
                "ecommerce seller grievance officer ticket refund cancellation late delivery",
            ),
            (
                "ta",
                "ஆன்லைன் விற்பனையாளர்கள் மற்றும் இணையதளங்கள் புகார் அதிகாரி விவரங்களை வழங்கி, "
                "புகார் எண் கொடுத்து தாமதமான அல்லது பழுதான பொருட்களுக்கு நியாயமான தீர்வு "
                "அளிக்க வேண்டும்.",
                "ஆன்லைன் விற்பனையாளர் புகார் எண் பணம் திரும்ப தாமதம்",
            ),
        ],
    },
    {
        "source_key": "ejagriti-commission",
        "title": "e-Jagriti — District Consumer Disputes Redressal Commission Filing",
        "publisher": "Department of Consumer Affairs / Tamil Nadu Commissions",
        "official_url": "https://e-jagriti.gov.in",
        "jurisdiction_code": "IN-TN",
        "category_code": "defective_product",
        "version_label": "v1.0",
        "status": "published",
        "chunks": [
            (
                "en",
                "If seller escalation and pre-litigation helpline outreach do not resolve the "
                "dispute, consumers can prepare an organised complaint package with invoices, "
                "communication history, and defect proof for District Consumer Commission "
                "filing via e-Jagriti.",
                "district commission e-jagriti formal complaint defective product warranty",
            ),
            (
                "ta",
                "விற்பனையாளர் மற்றும் உதவி மையம் மூலம் தீர்வு கிடைக்காத நிலையில், ரசீது மற்றும் "
                "ஆதாரங்களுடன் மாவட்ட நுகர்வோர் ஆணையத்தில் e-Jagriti வழியாக முறையான புகார் "
                "தாக்கல் செய்யலாம்.",
                "மாவட்ட நுகர்வோர் ஆணையம் e-Jagriti புகார் ரசீது",
            ),
        ],
    },
    {
        "source_key": "tn-consumer-protection",
        "title": "Tamil Nadu Civil Supplies & Consumer Protection Guidance",
        "publisher": "Government of Tamil Nadu",
        "official_url": "https://www.consumer.tn.gov.in/",
        "jurisdiction_code": "IN-TN",
        "category_code": "warranty_repairs",
        "version_label": "v1.0",
        "status": "published",
        "chunks": [
            (
                "en",
                "Tamil Nadu consumers facing unresolved warranty, repair, or overcharging issues "
                "should keep the purchase invoice, warranty terms, and service job sheets to "
                "document service deficiency before approaching state or national channels.",
                "tamil nadu warranty service job sheet overcharging billing consumer",
            ),
            (
                "ta",
                "தமிழ்நாட்டில் உத்தரவாதம், பழுது அல்லது அதிக கட்டணப் பிரச்சினைகளுக்கு கொள்முதல் "
                "ரசீது, உத்தரவாத அட்டை மற்றும் சர்வீஸ் சீட்டுகளை பாதுகாத்து வைக்க வேண்டும்.",
                "தமிழ்நாடு உத்தரவாதம் பழுது சர்வீஸ் ரசீது கட்டணம்",
            ),
        ],
    },
]

DEFAULT_RULES: list[dict[str, Any]] = [
    {
        "rule_key": "tn_non_delivery_escalation",
        "category_code": "non_delivery",
        "title": "Non-Delivery Escalation Route (Tamil Nadu / India)",
        "version_number": 1,
        "status": "published",
        "required_facts": ["seller_or_brand", "order_reference", "amount"],
        "recommended_evidence": [
            "Order confirmation & invoice",
            "Payment proof / UTR or card statement",
            "Courier tracking screenshot",
            "Seller support chat or email replies",
        ],
        "route_name": "Seller Grievance Officer -> National Consumer Helpline (NCH 1915)",
        "official_url": "https://consumerhelpline.gov.in",
        "source_key": "ecomm-rules-2020",
        "next_steps": [
            "Send a written follow-up to the seller's grievance officer citing your order ID.",
            "Keep screenshots of promised delivery dates and tracking status.",
            "If unresolved after contacting the seller, register on NCH (1915) yourself.",
        ],
    },
    {
        "rule_key": "tn_refund_delay_route",
        "category_code": "refund_replacement",
        "title": "Delayed Refund / Cancellation Route (Tamil Nadu / India)",
        "version_number": 1,
        "status": "published",
        "required_facts": ["seller_or_brand", "order_reference", "amount"],
        "recommended_evidence": [
            "Cancellation or return confirmation",
            "Original payment receipt / transaction ID",
            "Promised refund timeline communication",
        ],
        "route_name": "Seller Grievance Desk -> National Consumer Helpline (NCH 1915)",
        "official_url": "https://consumerhelpline.gov.in",
        "source_key": "cpa-2019-nch",
        "next_steps": [
            "Verify your bank/card statement for refund credit using the transaction reference.",
            "Share the written refund request draft with the seller's grievance officer.",
            "Escalate via NCH (1915) or payment dispute channel if no written reply arrives.",
        ],
    },
    {
        "rule_key": "tn_defective_warranty_route",
        "category_code": "defective_product",
        "title": "Defective Product & Warranty Route (Tamil Nadu / India)",
        "version_number": 1,
        "status": "published",
        "required_facts": ["seller_or_brand", "amount"],
        "recommended_evidence": [
            "Purchase invoice and warranty card",
            "Clear photos or video showing the defect",
            "Service center job sheets or refusal replies",
        ],
        "route_name": "Brand Service Escalation -> NCH (1915) / e-Jagriti Consumer Commission",
        "official_url": "https://e-jagriti.gov.in",
        "source_key": "ejagriti-commission",
        "next_steps": [
            "Request written acknowledgement or a job sheet from the authorised service center.",
            "State clearly whether you seek repair, replacement, or refund.",
            "Use NCH (1915) for pre-litigation mediation, or e-Jagriti for formal filing.",
        ],
    },
    {
        "rule_key": "tn_warranty_repair_route",
        "category_code": "warranty_repairs",
        "title": "Warranty & After-Sales Service Route (Tamil Nadu / India)",
        "version_number": 1,
        "status": "published",
        "required_facts": ["seller_or_brand"],
        "recommended_evidence": [
            "Warranty card / terms copy",
            "Purchase invoice with serial number",
            "Repair job sheets and visit dates",
        ],
        "route_name": "Authorised Brand Grievance Desk -> TN Consumer Protection / NCH",
        "official_url": "https://www.consumer.tn.gov.in/",
        "source_key": "tn-consumer-protection",
        "next_steps": [
            "Compile all service request numbers and visit dates chronologically.",
            "Send a written escalation to the manufacturer's customer-care head.",
            "Prepare your complaint package for NCH or e-Jagriti if service remains incomplete.",
        ],
    },
    {
        "rule_key": "tn_billing_service_route",
        "category_code": "billing_overcharge",
        "title": "Billing / Overcharging & Service Quality Route",
        "version_number": 1,
        "status": "published",
        "required_facts": ["seller_or_brand", "amount"],
        "recommended_evidence": [
            "Itemised bill or invoice showing overcharge",
            "Payment confirmation or bank statement",
            "Written complaint sent to the service provider",
        ],
        "route_name": "Provider Billing Desk -> National Consumer Helpline (NCH 1915)",
        "official_url": "https://consumerhelpline.gov.in",
        "source_key": "cpa-2019-nch",
        "next_steps": [
            "Request an itemised breakdown and written correction from the provider.",
            "Preserve receipts and prior written correspondence.",
            "Escalate through NCH (1915) or the relevant sector regulator if unresolved.",
        ],
    },
    {
        "rule_key": "tn_service_quality_route",
        "category_code": "service_quality",
        "title": "Service Deficiency Route (Tamil Nadu / India)",
        "version_number": 1,
        "status": "published",
        "required_facts": ["seller_or_brand"],
        "recommended_evidence": [
            "Service agreement, booking receipt, or invoice",
            "Photos/messages showing incomplete or poor work",
            "Follow-up messages sent to the provider",
        ],
        "route_name": "Provider Escalation -> National Consumer Helpline (NCH 1915)",
        "official_url": "https://consumerhelpline.gov.in",
        "source_key": "cpa-2019-nch",
        "next_steps": [
            "Document what was promised versus what was delivered.",
            "Send a written rectification or refund request to the provider.",
            "Escalate via NCH (1915) or e-Jagriti if no resolution is provided.",
        ],
    },
]


class LocalRelationalRepository:
    """Thread-safe SQLite store mirroring the approved THEERVU relational schema."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._init_schema()
        self._seed_defaults()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    email TEXT NOT NULL UNIQUE,
                    full_name TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    preferred_locale TEXT NOT NULL DEFAULT 'en',
                    role_code TEXT NOT NULL DEFAULT 'user',
                    is_active INTEGER NOT NULL DEFAULT 1,
                    notification_preferences TEXT NOT NULL DEFAULT '{}',
                    deletion_requested_at TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS guest_sessions (
                    guest_session_id TEXT PRIMARY KEY,
                    token_hash TEXT NOT NULL UNIQUE,
                    preferred_locale TEXT NOT NULL DEFAULT 'en',
                    expires_at TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS password_reset_tokens (
                    token_hash TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    email TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    used_at TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS cases (
                    case_id TEXT PRIMARY KEY,
                    case_reference TEXT NOT NULL UNIQUE,
                    owner_user_id TEXT,
                    guest_session_id TEXT,
                    user_email TEXT NOT NULL DEFAULT '',
                    title TEXT NOT NULL,
                    category_code TEXT NOT NULL,
                    category_label TEXT NOT NULL,
                    locale TEXT NOT NULL DEFAULT 'en',
                    jurisdiction_code TEXT NOT NULL DEFAULT 'IN-TN',
                    description TEXT NOT NULL,
                    seller_or_brand TEXT NOT NULL DEFAULT '',
                    order_reference TEXT NOT NULL DEFAULT '',
                    incident_date TEXT NOT NULL DEFAULT '',
                    amount TEXT NOT NULL DEFAULT '',
                    expected_outcome TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'draft',
                    classification_confidence REAL NOT NULL DEFAULT 0.0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS case_events (
                    case_event_id TEXT PRIMARY KEY,
                    case_id TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS evidence_files (
                    evidence_file_id TEXT PRIMARY KEY,
                    case_id TEXT NOT NULL,
                    owner_user_id TEXT NOT NULL,
                    object_key TEXT NOT NULL UNIQUE,
                    original_filename TEXT NOT NULL,
                    media_type TEXT NOT NULL,
                    file_size_bytes INTEGER NOT NULL,
                    checksum_sha256 TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS evidence_jobs (
                    job_id TEXT PRIMARY KEY,
                    case_id TEXT NOT NULL,
                    evidence_file_id TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL UNIQUE,
                    status TEXT NOT NULL,
                    attempt_count INTEGER NOT NULL DEFAULT 0,
                    extractor_name TEXT NOT NULL,
                    safe_failure_code TEXT,
                    extracted_text_preview TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    completed_at TEXT
                );

                CREATE TABLE IF NOT EXISTS extracted_facts (
                    fact_id TEXT PRIMARY KEY,
                    case_id TEXT NOT NULL,
                    evidence_file_id TEXT,
                    fact_type TEXT NOT NULL,
                    candidate_value TEXT NOT NULL,
                    confirmed_value TEXT,
                    status TEXT NOT NULL,
                    source_page_number INTEGER,
                    confidence REAL NOT NULL DEFAULT 0.5,
                    confirmed_at TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS categories (
                    category_id TEXT PRIMARY KEY,
                    category_code TEXT NOT NULL UNIQUE,
                    name_en TEXT NOT NULL,
                    name_ta TEXT NOT NULL,
                    description TEXT NOT NULL,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS authority_directory (
                    authority_id TEXT PRIMARY KEY,
                    authority_code TEXT NOT NULL UNIQUE,
                    jurisdiction_code TEXT NOT NULL,
                    authority_name TEXT NOT NULL,
                    authority_channel TEXT NOT NULL,
                    official_url TEXT NOT NULL,
                    status TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS knowledge_sources (
                    source_id TEXT PRIMARY KEY,
                    source_key TEXT NOT NULL UNIQUE,
                    title TEXT NOT NULL,
                    publisher TEXT NOT NULL,
                    official_url TEXT NOT NULL,
                    jurisdiction_code TEXT NOT NULL,
                    category_code TEXT NOT NULL,
                    version_label TEXT NOT NULL,
                    status TEXT NOT NULL,
                    reviewer_actor TEXT,
                    effective_date TEXT,
                    last_checked_at TEXT,
                    review_by_date TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS knowledge_chunks (
                    chunk_id TEXT PRIMARY KEY,
                    source_id TEXT NOT NULL,
                    category_code TEXT NOT NULL,
                    jurisdiction_code TEXT NOT NULL,
                    locale TEXT NOT NULL,
                    excerpt_text TEXT NOT NULL,
                    keywords_text TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS resolution_rules (
                    rule_id TEXT PRIMARY KEY,
                    rule_key TEXT NOT NULL UNIQUE,
                    category_code TEXT NOT NULL,
                    title TEXT NOT NULL,
                    version_number INTEGER NOT NULL DEFAULT 1,
                    status TEXT NOT NULL,
                    definition_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS complaint_drafts (
                    draft_id TEXT PRIMARY KEY,
                    case_id TEXT NOT NULL,
                    owner_user_id TEXT NOT NULL,
                    locale TEXT NOT NULL DEFAULT 'en',
                    recipient_label TEXT NOT NULL,
                    subject_line TEXT NOT NULL,
                    body_text TEXT NOT NULL,
                    current_version INTEGER NOT NULL DEFAULT 1,
                    status TEXT NOT NULL DEFAULT 'draft',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS complaint_draft_versions (
                    version_id TEXT PRIMARY KEY,
                    draft_id TEXT NOT NULL,
                    version_number INTEGER NOT NULL,
                    subject_line TEXT NOT NULL,
                    body_text TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS chat_conversations (
                    conversation_id TEXT PRIMARY KEY,
                    owner_user_id TEXT,
                    case_id TEXT,
                    locale TEXT NOT NULL DEFAULT 'en',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS chat_messages (
                    message_id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    sender_role TEXT NOT NULL,
                    response_mode TEXT NOT NULL,
                    message_text TEXT NOT NULL,
                    citations_json TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS notifications (
                    notification_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    title TEXT NOT NULL,
                    message TEXT NOT NULL,
                    href TEXT,
                    is_read INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS audit_logs (
                    audit_id TEXT PRIMARY KEY,
                    actor_type TEXT NOT NULL,
                    actor_email TEXT NOT NULL,
                    action TEXT NOT NULL,
                    detail TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS reviews (
                    review_id TEXT PRIMARY KEY,
                    display_name TEXT NOT NULL,
                    context TEXT NOT NULL,
                    quote TEXT NOT NULL,
                    rating INTEGER NOT NULL DEFAULT 5,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS system_settings (
                    setting_key TEXT PRIMARY KEY,
                    setting_value TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )

    def _seed_defaults(self) -> None:
        now = utc_now_iso()
        review_by = utc_future_iso(days=180)[:10]
        eff_date = now[:10]
        with self._lock, self._connect() as conn:
            if conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 0:
                for item in DEFAULT_CATEGORIES:
                    conn.execute(
                        """
                        INSERT INTO categories (
                            category_id, category_code, name_en, name_ta, description,
                            is_active, updated_at
                        ) VALUES (?, ?, ?, ?, ?, 1, ?)
                        """,
                        (
                            str(uuid.uuid4()),
                            item["category_code"],
                            item["name_en"],
                            item["name_ta"],
                            item["description"],
                            now,
                        ),
                    )

            if conn.execute("SELECT COUNT(*) FROM authority_directory").fetchone()[0] == 0:
                for auth in DEFAULT_AUTHORITIES:
                    conn.execute(
                        """
                        INSERT INTO authority_directory (
                            authority_id, authority_code, jurisdiction_code, authority_name,
                            authority_channel, official_url, status, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            str(uuid.uuid4()),
                            auth["authority_code"],
                            auth["jurisdiction_code"],
                            auth["authority_name"],
                            auth["authority_channel"],
                            auth["official_url"],
                            auth["status"],
                            now,
                        ),
                    )

            if conn.execute("SELECT COUNT(*) FROM knowledge_sources").fetchone()[0] == 0:
                for src in DEFAULT_SOURCES:
                    source_id = str(uuid.uuid4())
                    conn.execute(
                        """
                        INSERT INTO knowledge_sources (
                            source_id, source_key, title, publisher, official_url,
                            jurisdiction_code, category_code, version_label, status,
                            reviewer_actor, effective_date, last_checked_at, review_by_date,
                            created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'system-seed', ?, ?, ?, ?, ?)
                        """,
                        (
                            source_id,
                            src["source_key"],
                            src["title"],
                            src["publisher"],
                            src["official_url"],
                            src["jurisdiction_code"],
                            src["category_code"],
                            src["version_label"],
                            src["status"],
                            eff_date,
                            now,
                            review_by,
                            now,
                            now,
                        ),
                    )
                    for locale, excerpt, keywords in src["chunks"]:
                        conn.execute(
                            """
                            INSERT INTO knowledge_chunks (
                                chunk_id, source_id, category_code, jurisdiction_code,
                                locale, excerpt_text, keywords_text, created_at
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                str(uuid.uuid4()),
                                source_id,
                                src["category_code"],
                                src["jurisdiction_code"],
                                locale,
                                excerpt,
                                keywords,
                                now,
                            ),
                        )

            if conn.execute("SELECT COUNT(*) FROM resolution_rules").fetchone()[0] == 0:
                for rule in DEFAULT_RULES:
                    definition = {
                        "required_facts": rule["required_facts"],
                        "recommended_evidence": rule["recommended_evidence"],
                        "route_name": rule["route_name"],
                        "official_url": rule["official_url"],
                        "source_key": rule["source_key"],
                        "next_steps": rule["next_steps"],
                    }
                    conn.execute(
                        """
                        INSERT INTO resolution_rules (
                            rule_id, rule_key, category_code, title, version_number,
                            status, definition_json, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            str(uuid.uuid4()),
                            rule["rule_key"],
                            rule["category_code"],
                            rule["title"],
                            rule["version_number"],
                            rule["status"],
                            json.dumps(definition),
                            now,
                        ),
                    )

            if conn.execute("SELECT COUNT(*) FROM system_settings").fetchone()[0] == 0:
                defaults = {
                    "platform_name": "THEERVU",
                    "hero_announcement": "Every problem deserves a solution",
                    "default_language": "en",
                    "maintenance_notice": "",
                }
                conn.execute(
                    """
                    INSERT INTO system_settings (setting_key, setting_value, updated_at)
                    VALUES ('site', ?, ?)
                    """,
                    (json.dumps(defaults), now),
                )

    def execute_query(self, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        """Run a SELECT query and return rows as dictionaries."""

        with self._lock, self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [dict(row) for row in rows]

    def execute_one(self, sql: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
        """Run a SELECT query and return the first row or None."""

        rows = self.execute_query(sql, params)
        return rows[0] if rows else None

    def execute_write(self, sql: str, params: tuple[Any, ...] = ()) -> int:
        """Run an INSERT/UPDATE/DELETE statement inside a transaction."""

        with self._lock, self._connect() as conn:
            cursor = conn.execute(sql, params)
            conn.commit()
            return cursor.rowcount

    def record_audit(self, *, actor_type: str, actor_email: str, action: str, detail: str) -> None:
        """Append an audit entry without storing sensitive payloads."""

        self.execute_write(
            """
            INSERT INTO audit_logs (audit_id, actor_type, actor_email, action, detail, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (str(uuid.uuid4()), actor_type, actor_email, action, detail[:500], utc_now_iso()),
        )

    def create_notification(
        self,
        *,
        user_id: str,
        kind: str,
        title: str,
        message: str,
        href: str | None = None,
    ) -> None:
        """Create a genuine event notification for a user."""

        self.execute_write(
            """
            INSERT INTO notifications (
                notification_id, user_id, kind, title, message, href, is_read, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, 0, ?)
            """,
            (str(uuid.uuid4()), user_id, kind, title, message, href, utc_now_iso()),
        )
