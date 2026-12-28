# THEERVU Phase 6 – Final Integration & Readiness Report

**Date:** 2026-12-28

## 1. Admin Bootstrap & Security
- **Design:** Single server-side environment-based Super Admin authentication (`ADMIN_EMAIL`, `ADMIN_PASSWORD`, `SESSION_SECRET` in root `.env`) plus RBAC staff roles (`content_manager`, `knowledge_reviewer`, `support_operator`). No admin secrets exist in `NEXT_PUBLIC_*` browser variables.
- **Root `.env` status:** `ADMIN_EMAIL` and `ADMIN_PASSWORD` are currently empty and must be configured by the owner locally in Windows PowerShell 5.1:
  ```powershell
  # Edit root .env (never commit) and set:
  # ADMIN_EMAIL=your-staff-email
  # ADMIN_PASSWORD="your-strong-password"
  ```

## 2. Verified Knowledge Dataset & Pending-Verification Proposal
- Live official sources were not fetched/verified in this offline/sandboxed environment. Per strict rules, **no fabricated sources or unverified approved records** were inserted into `theervu_dev`.
- **Pending-verification import proposal** (to be reviewed & verified by an authorised `knowledge_reviewer` via `/admin/knowledge-sources` before publishing):
  1. **National Consumer Helpline (NCH 1915)** — Department of Consumer Affairs, Govt. of India (`https://consumerhelpline.gov.in`, `IN-TN`, `refund_replacement`, `draft` / `pending_verification`)
  2. **Consumer Protection (E-Commerce) Rules, 2020** — Ministry of Consumer Affairs (`https://consumeraffairs.gov.in`, `IN-TN`, `non_delivery`, `draft` / `pending_verification`)
  3. **e-Jagriti Consumer Commission Portal** — Department of Consumer Affairs / TN Commissions (`https://e-jagriti.gov.in`, `IN-TN`, `defective_product`, `draft` / `pending_verification`)
  4. **TN Civil Supplies & Consumer Protection Dept** — Government of Tamil Nadu (`https://www.consumer.tn.gov.in/`, `IN-TN`, `warranty_repairs`, `draft` / `pending_verification`)

## 3. RAG Quality Validation (`test_rag_quality_postgresql.py`)
- Tested against live `theervu_dev` (`PostgreSQL 17.10`):
  - English query, Tamil query, and mixed Tamil-English query → retrieved published source with URL citation.
  - Unrelated query → safely abstained (`abstained=True`).
  - Wrong jurisdiction (`IN-KA` vs `IN-TN`) → safely abstained.
  - Expired source (`review_by_date < today`) → excluded.
  - Withdrawn source (`status='withdrawn'`) → excluded.
- **Limitation of token-based scoring:** Exact token overlap does not capture morphological inflections in Tamil or English synonyms without stemming/PostgreSQL `tsvector` dictionaries; vector embeddings remain deferred until real-world retrieval failure cases justify them.

## 4. OCR & Background Worker Status
- **Runtime environment check:** `TESSERACT_BIN=None`, `PYMUPDF_INSTALLED=False`, `PYTESSERACT_INSTALLED=False`.
- **Text & built-in PDF stream extraction:** Works (`completed`).
- **Scanned PDFs / images:** Safely returns `ocr_unavailable` (`OCR_PROVIDER_NOT_CONFIGURED`) without crashing or leaking evidence externally.
- **Windows OCR setup (when needed):** Install Tesseract OCR for Windows, add it to `PATH`, install `pymupdf` and `pytesseract` into `.venv`, and set `OCR_PROVIDER=tesseract` in root `.env`.
- **Worker (`services/worker`):** Idempotent task wrapper (`process_evidence_extraction`) currently targets `LocalRelationalRepository` (SQLite); API evidence routes run extraction directly against PostgreSQL.

## 5. Frontend API Cutover Status
- **Proxy & client ready:** `apps/web/next.config.ts` rewrites `/api/v1/:path*` to FastAPI, and `apps/web/src/lib/api/api-client.ts` defines the full `API_V1_ENDPOINTS` catalog.
- **Not yet switched:** Next.js Server Components (`apps/web/src/app/(workspace)/app/page.tsx`, etc.) and the 14 UI components still call Next.js `/api/*` + `readStore()` (`apps/web/.data/theervu-store.json`) so existing user sessions and data remain functional until SSR cookie forwarding and UI component switchover are executed together.

## 6. Legacy Data Reconciliation Plan (`apps/web/.data/theervu-store.json`)
Preserved intact (not deleted or modified):
- **1 user:** `274fa1fb-d265-47a6-a990-0b0da3f62395` (has scrypt password hash).
- **1 case:** `THV-2026-00941A` (owned by `274fa1fb-...`, category `Refund or replacement`, status `resolved`).
- **1 document:** `DOC-3C3D343D` (`9087251849.JPG`, 158,095 bytes, stored in `apps/web/.data/uploads/DOC-3C3D343D.jpg`).
- **2 notifications:** `b13d72b0-...` (`document`, read) and `9a4970b0-...` (`case`, read).
- **6 categories, 3 draft/pending knowledge sources, 3 review/draft rules, 23 audit logs.**
- **Reconciliation order (requires owner approval before execution):** Import user (`identity_users` + `identity_user_profiles`), import case (`case_records` + `case_intake_details`), copy `DOC-3C3D343D.jpg` into private `EVIDENCE_STORAGE_DIR` and record `evidence_files`, import notifications/audit logs, verify SHA-256 checksum, then archive (do not delete) `.data/theervu-store.json`.
