# THEERVU Phase 6 Audit & Implementation Status

**Last verified:** 2026-12-28

This document records the verified implementation state across the repository against the **THEERVU Phase 6 – Full Development Handoff** brief using strict status labels:

`Designed` | `Scaffolded` | `Implemented` | `Tested` | `Integrated` | `Production-ready`

---

## 1. Environment & Toolchain Verified

| Component | Version / Config | Status |
|---|---|---|
| Python | 3.13.17 (`.venv` 3.13.18 via `uv 0.14.0`) | Tested |
| Node.js / npm | `v24.24.0` / `npm 11.1.0` | Tested |
| Root `.env` | Not present (`.env.example` only; `DATABASE_URL` unset) | Designed |
| Frontend `apps/web/.env.local` | Local `SESSION_SECRET`, `ADMIN_EMAIL`, quoted `ADMIN_PASSWORD` | Tested |

---

## 2. Repository Gap Audit & Module Status

| Module / Area | Location | Current Status | Notes & Verified Reality |
|---|---|---|---|
| Public website | `apps/web/src/app/(public)/` | **Tested** | Landing page, hero, trust strip, scenario carousel, public pages, EN/TA Google Translate switcher. |
| Frontend auth & sessions | `apps/web/src/app/api/auth/*`, `src/lib/server/auth.ts` | **Tested** | Local Next.js `scrypt` hashing + signed `HttpOnly` cookie sessions (`login`, `register`, `logout`, `me`, `change-password`, `forgot-password`, `reset-password`). Not yet wired to FastAPI `/api/v1`. |
| User dashboard (`/app`) | `apps/web/src/app/(workspace)/app/` | **Tested** | Protected workspace with real case counts, drafts, recent cases, documents, guides, notifications, account, and help. |
| Private evidence upload | `apps/web/src/app/api/documents/` | **Tested** | Local private storage (`apps/web/.data/uploads/`), ownership check, magic-byte validation, SHA-256 checksum, private download/delete. Not yet wired to FastAPI/object storage. |
| Guided journey secondary steps | `apps/web/src/app/(workspace)/app/problem/*` | **Scaffolded** | `/start` and `/evidence` are functional; `describe`, `processing`, `review-facts`, `summary`, `resolution`, `evidence-checklist`, `complaint-preparation`, `next-steps` remain structural placeholders pending worker/RAG/LLM backend. |
| Admin console (`/admin`) | `apps/web/src/app/(admin-workspace)/admin/`, `src/app/api/admin/*` | **Tested** | Protected by `.env.local` credentials; live dashboard metrics, trends, users, cases status management, categories, knowledge sources, resolution rules, review moderation, settings, audit logs. |
| Chatbot UI | `apps/web/src/components/chatbot/assistant-launcher.tsx` | **Tested** | Fixed compact floating assistant with keyword/FAQ replies and disclaimer; **FAQ-only** (not RAG/LLM). |
| Backend API (`services/api`) | `services/api/src/theervu/` | **Scaffolded / Tested (Foundation)** | FastAPI lifecycle, config, correlation ID middleware, exception handlers, `/health/live`, `/health/ready`, and SQLAlchemy models (`identity`, `cases`, `classification`, `knowledge`, `evidence`) exist with 61 passing unit tests. **No `/api/v1/*` business routes or Alembic revisions exist yet.** |
| Database migrations | `services/api/alembic/` | **Scaffolded** | `alembic/env.py` configured; `alembic/versions/` has only `README.md`. No migrations generated or applied (`DATABASE_URL` not configured). |
| Background worker | `services/worker/` | **Scaffolded** | `pyproject.toml` (`celery`, `redis`) only; no worker tasks or extraction code yet. |
| Shared contracts | `packages/` | **Designed** | Directory empty; OpenAPI/typed client contracts not generated yet. |
| RAG & LLM adapter | Backend / AI layer | **Designed** | Not implemented yet; awaiting owner provider selection, credentials, and approved source corpus. |

---

## 3. Recent Fix Log (Upload 404 & Error Handling)

1. **Root cause of `404 (Not Found)` + `"Network error during upload."`**:
   - Calling `(event.currentTarget as HTMLFormElement).reset()` after `await fetch(...)` in `DocumentsManager` threw a `TypeError` (in React, `event.currentTarget` becomes `null` after `await`), which entered the `catch` block and masked success/errors as `"Network error during upload."`.
   - Calling `await res.json()` unconditionally also threw `SyntaxError` on non-JSON responses (such as a `404` HTML page when `next dev` held a stale route manifest before server restart).
2. **Fixes implemented**:
   - Replaced `event.currentTarget.reset()` with React refs (`formRef`, `fileInputRef`) in `apps/web/src/components/workspace/documents-manager.tsx`.
   - Added safe JSON/text response parsing (`apps/web/src/lib/api/safe-json.ts`) so non-JSON `404`/`500` responses report the actual HTTP status and restart hint instead of a generic network error.
   - Added magic-byte content sniffing (`.pdf`, `.png`, `.jpg`/`.jpeg`, `.webp`, `.txt`) and SHA-256 checksum calculation in `apps/web/src/app/api/documents/route.ts`.
   - Added `?caseId=` preselection between `/app/cases/[caseId]` and `/app/documents`.
   - Set `turbopack.root` in `apps/web/next.config.ts` to eliminate workspace root resolution warnings.

---

## 4. Explicit Owner Decisions / Blockers Required Before Full Backend Phase 6

1. **PostgreSQL / Supabase `DATABASE_URL` & initial Alembic migration approval** (no migrations generated/applied without owner approval).
2. **Object storage provider** (e.g., Supabase Storage / S3-compatible bucket) for moving `apps/web/.data/uploads/` to FastAPI-managed private object storage.
3. **OCR provider & Redis broker** for `services/worker` extraction jobs.
4. **LLM provider/model selection & server-side credentials** after Tamil/English quality, privacy, and retention review.
5. **Knowledge source reviewers/approvers** for publishing verified Tamil Nadu consumer guidance.
