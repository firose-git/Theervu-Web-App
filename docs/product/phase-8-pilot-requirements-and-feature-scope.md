# THEERVU — Phase 8 Pilot Requirements and Feature Scope

**Date:** 2026-12-29  
**Baseline Commit:** `f18196f`  
**Status:** Verified against repository code.

## 1. Feature Readiness Matrix

| Area | Feature | Actual State | Test Evidence | Pilot Status | Required Action |
|---|---|---|---|---|---|
| Public | `/`, `/about`, `/how-it-works`, `/supported-issues`, `/help` | Implemented SSR static pages | Phase 6/7 `next build` (`62/62` routes) | **Ready** | Final Tamil/English copy review |
| Public | `/privacy`, `/terms`, `/contact` | Placeholder copy present in source | Inspected 2026-12-29 | **Requires remediation** | Finalize legally reviewed notices & verified support contact |
| Auth | Register, login, logout, password reset, `scrypt`, fail-closed prod cookies, PG session revocation | Implemented in FastAPI + PG | Unit + isolated integration tests PASS; PG suite passed in Phase 7 on host | **Ready** | Rotate `SESSION_SECRET` / `ADMIN_PASSWORD` before pilot |
| Cases | Create, list, detail, update, events, IDOR owner isolation | Implemented in FastAPI + PG | `test_full_user_journey_and_idor_isolation` PASS | **Ready** | None |
| Evidence | Upload/download (`.pdf`, `.png`, `.jpg`, `.jpeg`, `.webp`, `.txt`, 5 MB, magic bytes, UUID keys, `nosniff`, `content_base64` cap) | Implemented in FastAPI + private local storage | Unit & integration tests PASS | **Ready with limitations** | Document no ClamAV malware scanning |
| OCR | Digital PDF & `.txt` extraction; image & scanned PDF OCR | Text & digital PDF work; images/scanned PDFs return `ocr_unavailable`/`ocr_required` | `test_worker_idempotency_and_missing_file` & Phase 7 tests PASS | **Ready with limitations** | Clearly inform pilot users OCR is unavailable unless local Tesseract is installed |
| Facts | Candidate vs confirmed separation, edit/reject/confirm | Implemented | Unit/integration tests PASS | **Ready** | None |
| Resolution | Classification, rules engine, RAG with expiration & abstention | Implemented (4 published official sources, 8 bilingual chunks) | Phase 6/7 tests | **Ready** | Periodic human legal/source verification (`review_by=2027-06-26`) |
| Drafts | Editable drafts + immutable version history | Implemented | Isolated & PG integration tests | **Ready** | None |
| Chatbot | FAQ + grounded RAG + prompt-injection defense + abstention | Implemented (`LLM_PROVIDER=none` deterministic mode) | `test_llm_safety_sanitization_and_prohibited_claims` PASS | **Ready** | Keep external LLM disabled until privacy approval |
| Guides | `/app/guides` | Still reads legacy JSON store (`readStore()`) | Inspected 2026-12-29 | **Ready with limitations** | Add public/user `/api/v1/knowledge-sources` endpoint in follow-up |
| Admin | Separate login (rate-limited `20/60s`), RBAC, dashboard, cases, users, categories, sources, rules, content, settings, audit logs | Migrated to `/api/v1/admin/*` + `fetchFastApiSSR` in Phase 7 | `tsc`, `lint`, `build`, unit tests PASS | **Ready** | Keep legacy `apps/web/src/app/api/**` untouched pending retirement |
| Worker | Idempotent extraction task | Implemented; Celery/Redis optional and not running continuously | Unit/integration tests PASS | **Ready with limitations** | Inline extraction handles pilot; enable Celery/Redis when scaling |

## 2. Out of Pilot Scope

- Uncontrolled public launch or paid acquisition.
- Markets outside Tamil Nadu, India.
- External paid OCR or external LLM processing of private user evidence.
- Automated complaint submission to third-party portals.
- Mobile native applications (desktop-first responsive web only).
- Removal of legacy `apps/web/src/app/api/**` files (preserved pending formal retirement approval).

## 3. OCR Evaluation Summary

- **Current host status:** `tesseract`, `pymupdf`, and `pytesseract` are not installed; `OCR_PROVIDER=none`.
- **Recommendation for pilot:** Proceed with **text and digital PDF extraction** plus **manual fact entry/confirmation** for image uploads (with an explicit UI/onboarding note that scanned/photo OCR is not yet active). If scanned-document OCR becomes mandatory before launch, install local **Tesseract OCR** (with English + Tamil traineddata `eng` + `tam`) plus `pymupdf` and `pytesseract` inside `.venv` — keeping 100% of evidence local with zero external API exposure.
