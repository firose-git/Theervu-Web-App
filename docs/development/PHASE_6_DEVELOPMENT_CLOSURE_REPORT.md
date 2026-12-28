# THEERVU – Phase 6 Development Closure Report

**Date:** 2026-12-28  
**Phase Status:** **Phase 6 Complete for Approved Development Scope** *(Development-ready & Integration-tested; not yet Pilot-ready or Production-ready)*

---

## 1. Live Full-Stack E2E & Operational Verification
- **Live Next.js (`:3000`) ↔ `/api/v1/*` ↔ FastAPI (`:8000`) ↔ PostgreSQL (`theervu_dev`) E2E:**
  - FastAPI `GET /` (`200`), `GET /favicon.ico` (`204`), `GET /health/ready` (`200`, `database: connected`).
  - **11 Public SSR pages** (`/`, `/how-it-works`, `/about`, `/supported-issues`, `/help`, `/contact`, `/privacy`, `/terms`, `/login`, `/register`, `/admin/login`): **11/11 `200 OK`**.
  - **User flow via proxy & `HttpOnly` cookies:** Register → `/app`, `/app/cases`, `/app/documents`, `/app/notifications`, `/app/account` SSR (`5/5 200 OK`) → Create case → `/app/cases/[caseId]` SSR (`200 OK`) → Upload evidence → Confirm facts → Guidance/RAG → Chatbot conversation & reply → Draft creation → Mark notifications read → Logout.
  - **Admin flow via proxy:** Admin login (`.env` credentials) → `/admin` SSR (`200 OK`) → `/api/v1/admin/knowledge-sources` (`200 OK`) → Logout.

## 2. PostgreSQL Worker Operational Results
- Verified in `services/api/tests/integration/test_worker_operational_postgresql.py` against `theervu_dev`:
  - `process_evidence_extraction_pg` executed on a real `EvidenceFile`, persisted `completed` in `evidence_processing_jobs`, and saved candidate facts in `extracted_facts` (`status='candidate'`).
  - Re-running the same file returned `idempotent_replay=True` with no duplicate job or fact rows.
  - Missing stored file returned `status='failed'`, `reason='STORED_FILE_MISSING'`.

## 3. Knowledge & Legacy Data Audit (Verified on `theervu_dev`)
- **Published official sources:** `4` (`https://consumerhelpline.gov.in`, `https://e-jagriti.gov.in`, `https://www.tnpds.gov.in`, `https://consumeraffairs.gov.in`), `review_by=2027-06-26`, `8` bilingual chunks (`en` + `ta`), `4` authorities, `4` deterministic rules.
- **Legacy pending sources:** `3` unverified legacy entries retained as `pending_verification`.
- **Reconciled legacy data:** `1` user, `1` case (`THV-2026-00941A` owner verified), `1` document (`DOC-3C3D343D.jpg`, `158,095` bytes, `SHA256_MATCH=True` in private storage), `2` notifications, `25` audit logs.
- **Preservation:** `apps/web/.data/theervu-store.json`, `apps/web/.data/uploads/`, and `apps/web/.data/backup-20261228/` remain intact; `mehfil-db` was never accessed or modified.

## 4. Documented Limitation: Image & Scanned-PDF OCR
- **Current status:** Text uploads and digital PDFs work (`completed`). JPG/PNG images and scanned PDFs safely return `ocr_unavailable` (`OCR_PROVIDER_NOT_CONFIGURED`) because `tesseract`, `pymupdf`, and `pytesseract` are not installed on this Windows host. No private evidence is sent externally.
- **Local Windows 11 Installation Instructions (when enabling local OCR):**
  ```powershell
  # 1. Install Tesseract OCR for Windows (UB Mannheim / official installer) and add to PATH
  # 2. Install Python bindings into the project .venv:
  uv pip install --python .venv\Scripts\python.exe pymupdf pytesseract
  # 3. Set in root .env:
  # OCR_PROVIDER=tesseract
  ```

## 5. Security & Production Deployment Prerequisites
- **Verified in dev:** `HttpOnly` + `SameSite=Lax` cookies, `scrypt` password hashing, RBAC (`super_admin` + staff roles), auth/chat rate limiting, and `theervu_dev` ownership isolation.
- **Production deployment prerequisites (must be completed before pilot/production):**
  1. Rotate `ADMIN_PASSWORD` and `SESSION_SECRET` in `.env` / `apps/web/.env.local` (never reuse any credential previously shared in chat).
  2. Set `APP_ENV=production` and serve over HTTPS so `secure=True` cookies are enforced.
  3. Install local OCR (`tesseract` + `pymupdf` + `pytesseract`) if image/scanned-PDF extraction is required for pilot.
  4. Configure automated PostgreSQL backups (`pg_dump`), monitoring/alerting, and Redis/Celery if asynchronous background queues are enabled.

## 6. Final Verification Commands & Results
- `uv run --project services/api ruff check services/api/src services/api/tests services/worker/src` → **PASS (`RUFF_EXIT=0`)**
- `uv run --project services/api mypy services/api/src` → **PASS (`MYPY_EXIT=0`, 56 source files)**
- `uv run --project services/api pytest services/api/tests` → **PASS (`74 passed, 1 warning in 15.57s`)** *(9 live PostgreSQL integration tests)*
- `npm --prefix apps/web run typecheck` → **PASS (`TSC_EXIT=0`)**
- `npm --prefix apps/web run lint` → **PASS (`LINT_EXIT=0`)**
- `npm --prefix apps/web run build` → **PASS (`BUILD_EXIT=0`, 62/62 routes)**

**Next Phase:** **Phase 7 – Testing and Security**
