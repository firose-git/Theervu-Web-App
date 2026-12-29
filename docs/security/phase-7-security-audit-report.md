# THEERVU — Phase 7 Security Audit Report

**Date:** 2026-12-29  
**Phase:** Phase 7 — Testing and Security  
**Classification:** Internal Technical Security Review *(not a third-party certification)*

## 1. Authentication & Authorization

- **Password hashing:** `scrypt` (`n=16384, r=8, p=1`, 16-byte random salt, `hmac.compare_digest`). Verified.
- **Admin login rate limiting (`S1` — Fixed):** Added `admin_auth_rate_limiter` (`20` requests / `60s` per client host) to `POST /api/v1/admin/auth/login`, returning HTTP `429`.
- **Production cookie security (`S4` — Fixed):** `_set_user_cookie` and `_set_admin_cookie` now enforce `Secure=True` unconditionally whenever `APP_ENV=production` (no longer fail-open on missing `X-Forwarded-Proto`).
- **Session revocation (`S6` — Fixed for DB-backed sessions):** Added `revoke_pg_auth_session` and `is_pg_auth_session_active` using the existing `identity_authentication_sessions.revoked_at` column. User and DB-backed staff sessions are revoked on logout and rejected with `401 SESSION_REVOKED` thereafter.
  - **Residual risk:** `env-super-admin` authenticates via `.env` and has no FK row in `identity_users`, so its token remains stateless until `SESSION_SECRET` rotation or 24-hour expiry.
- **Rate limiter safety (`S5` — Fixed):** Added `threading.Lock` and stale-bucket pruning to `SlidingWindowRateLimiter`.
  - **Residual risk:** In-memory rate limiting is per-process; multi-worker deployments require Redis-backed rate limiting.

## 2. API & Transport Security

- **Security headers (`S3` — Fixed):** Added HTTP middleware in `services/api/src/theervu/api/application.py` setting:
  - `X-Content-Type-Options: nosniff`
  - `X-Frame-Options: DENY`
  - `Referrer-Policy: strict-origin-when-cross-origin`
  - `Strict-Transport-Security: max-age=31536000; includeSubDomains` (only when `APP_ENV=production`).
- **OpenAPI exposure (`S3` — Fixed):** `/docs`, `/redoc`, and `/openapi.json` are disabled when `APP_ENV=production`.
- **Evidence download headers (`S3` — Fixed):** Added `X-Content-Type-Options: nosniff` alongside `Cache-Control: private, no-store` and `Content-Disposition: attachment`.
- **Request size / base64 validation (`O2` — Fixed):** Bounded `EvidenceUploadPayload.content_base64` with `max_length=7_000_000`.
- **CORS:** Restricted allowlist from `CORS_ORIGINS`; explicit methods and headers.
- **SQL injection:** Static scan found no unsafe f-string SQL queries across `services/api/src/` or `services/worker/src/`.

## 3. Evidence & Document Processing Security

- **PDF decompression bomb protection (`S2` — Fixed):** `_extract_pdf_text_builtin` now uses `zlib.decompressobj().decompress(raw_stream, max_length=2_000_000)` and catches `zlib.error` safely.
- **Upload validation:** Enforces 5 MB limit, extension allowlist, MIME allowlist, magic bytes, UUID object keys, and `Path.resolve()` containment check.
- **OCR / Malware scanning:** Local OCR (`tesseract`, `pymupdf`, `pytesseract`) and ClamAV are not installed on host. Images and scanned PDFs safely return `ocr_unavailable` / `ocr_required` without external data transmission.

## 4. Frontend Security & Legacy Surface

- **XSS / Browser storage scan:** Zero matches for `dangerouslySetInnerHTML`, `innerHTML`, `outerHTML`, `document.write`, `eval(`, `new Function`, `localStorage`, or `sessionStorage` in `apps/web/src/`.
- **Public environment variables:** Only `NEXT_PUBLIC_API_BASE_URL` uses the `NEXT_PUBLIC_` prefix.
- **Admin UI split-brain remediation (`F1`, `F2`, `F3` — Fixed):**
  - Migrated all 4 admin client components and all 9 admin SSR pages to FastAPI `/api/v1/admin/*` and `fetchFastApiSSR(...)`.
  - Wired `admin_logout`, `admin_get_content`, `admin_moderate_review`, and `admin_create_staff` to PostgreSQL using existing tables (`operations_audit_logs`, `operations_user_feedback`, `identity_*`).
  - Kept all 24 legacy Next.js API route files under `apps/web/src/app/api/**` untouched as instructed; zero active frontend components call them.
  - `/app/guides/page.tsx` remains the only non-API page calling `readStore()` because no public/user `/api/v1/knowledge-sources` endpoint exists yet.

## 5. Secrets & Dependencies

- **Git tracking check:** Only `.env.example` and `apps/web/.env.example` are tracked. No `.env`, `.env.local`, `.data/`, `*.db`, `*.dump`, or backup files are tracked.
- **`npm audit`:** Blocked by sandbox network isolation; must be executed on host.
- **`apps/web/package.json`:** Dependency ranges use `"latest"`, mitigated by committed `package-lock.json`; pin versions in a future maintenance task.

## 6. Production Prerequisites

1. Rotate `ADMIN_PASSWORD` and `SESSION_SECRET` locally (never paste in chat).
2. Set `APP_ENV=production` behind HTTPS.
3. Configure automated PostgreSQL backups and monitoring.
4. Install local OCR if image/scanned-PDF extraction is required for pilot.
5. Evaluate ClamAV malware scanning before broad public upload access.
6. Configure Redis-backed rate limiting if running multiple API workers.
