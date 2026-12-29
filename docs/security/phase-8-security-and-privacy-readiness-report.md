# THEERVU — Phase 8 Security and Privacy Readiness Report

**Date:** 2026-12-29  
**Baseline Commit:** `f18196f`  
**Status:** Technical controls verified; pre-pilot human/operational actions remain open.

## 1. Security Controls Verified (Phase 7 + Phase 8 Recheck)

- **Authentication:** `scrypt` password hashing (`n=16384, r=8, p=1`, random 16-byte salt), `HttpOnly`, `SameSite=Lax`, fail-closed `Secure=True` in `APP_ENV=production`.
- **Session revocation:** DB-backed user and staff sessions checked against `identity_authentication_sessions.revoked_at`. *Residual risk:* `env-super-admin` remains stateless until `SESSION_SECRET` rotation or 24h expiry.
- **Rate limiting:** User auth (`60/60s`), admin login (`20/60s`), chat (`40/60s`) with `threading.Lock` and stale-bucket pruning. *Residual risk:* in-memory per process; use Redis before multi-worker scaling.
- **Authorization & IDOR:** Server-side ownership checks on cases, evidence, facts, drafts, chat, and notifications; RBAC permission factory on all admin routes.
- **Transport & API headers:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Strict-Transport-Security` in production; OpenAPI docs disabled in production.
- **Evidence security:** 5 MB cap, `content_base64` cap (`7_000_000`), extension/MIME allowlists, magic bytes, opaque UUID object keys, `Path.resolve()` containment, `Cache-Control: private, no-store`, `nosniff`.
- **PDF safety:** Bounded FlateDecode decompression (`2_000_000` bytes/stream) and safe `zlib.error` handling.
- **Secrets hygiene:** Only `.env.example` files tracked in Git; no secrets printed or committed.
- **Dependency audit:** **PASS (`0 vulnerabilities`)** verified on Windows host (`npm audit --prefix apps/web --omit=dev`). *(Blocked only inside Antigravity's network-isolated sandbox.)*

## 2. Privacy Readiness Review

- **Current `/privacy`, `/terms`, and `/contact` pages:** Updated in Phase 8 with clear, accurate pilot-stage notices matching actual app behavior (`LLM_PROVIDER=none`, `OCR_PROVIDER=none`, private owner-isolated storage, `scrypt` hashing, no outcome guarantee, no auto-submission, deletion request audit trail).
- **Remaining before inviting real external users:** Formal legal review of `/privacy` and `/terms` (including applicable Indian privacy law), plus publishing a verified support channel on `/contact`.

## 3. Credential Rotation Checklist (User-Operated — Never Paste in Chat)

- [ ] Rotate PostgreSQL `theervu_app` password locally and update `DATABASE_URL` in secret manager / `.env`.
- [ ] Generate a new 64+ character `SESSION_SECRET` and update backend environment.
- [ ] Rotate `ADMIN_PASSWORD` to a unique strong password (or transition to DB-backed staff accounts).
- [ ] Restart API and web services and verify `GET /health/ready`, user login, and admin login.
- [ ] Never share replacement values in chat, logs, or Git.

## 4. Malware Scanning Readiness

- **Current status:** No malware scanner (e.g., ClamAV) installed or integrated.
- **Risk:** Uploaded files could carry malware if redistributed.
- **Pilot mitigation:** Restrict uploads to the small invited cohort, enforce `Content-Disposition: attachment` + `X-Content-Type-Options: nosniff` + private owner-only download, and evaluate **ClamAV** (`clamd`) before broad public uploads. Never claim uploaded files are malware-free.
