# THEERVU — Phase 7 Functional Testing Report

**Date:** 2026-12-29  
**Phase:** Phase 7 — Testing and Security

## 1. Automated Verification Results

| Check | Command | Result | Evidence |
|---|---|---|---|
| Backend lint | `uv run --project services/api ruff check services/api/src services/api/tests services/worker/src` | **PASS** | Exit 0 (`All checks passed!`) |
| Backend typecheck | `uv run --project services/api mypy services/api/src` | **PASS** | Exit 0 (`Success: no issues found in 56 source files`) |
| Backend unit tests | `uv run --project services/api pytest services/api/tests/unit -v` | **PASS** | `69 passed, 1 warning in 4.66s` (includes 8 new Phase 7 security tests) |
| Non-PG integration tests | `uv run --project services/api pytest services/api/tests/integration/test_api_v1_end_to_end.py services/api/tests/integration/test_ocr_worker_and_e2e_journey.py -k "not postgresql" -v` | **PASS** | `4 passed, 1 deselected, 1 warning in 6.86s` |
| Live PostgreSQL integration tests (9 tests) | Full `uv run --project services/api pytest services/api/tests` | **BLOCKED (Sandbox)** | Sandbox blocks socket connection to `127.0.0.1:5432`; run on host PowerShell |
| Frontend typecheck | `npm --prefix apps/web run typecheck` | **PASS** | Exit 0 |
| Frontend lint | `npm --prefix apps/web run lint` | **PASS** | Exit 0 |
| Frontend production build | `npm --prefix apps/web run build` | **PASS** | Exit 0 (`62/62` routes, Next.js 16.5.3 Turbopack) |
| `npm audit` | `npm audit --prefix apps/web --omit=dev` | **BLOCKED (Sandbox)** | `getaddrinfo ENOTFOUND registry.npmjs.org` |

## 2. Totals Summary

- **Passed (executed in this session):** `73` pytest tests (`69` unit + `4` isolated integration), plus `ruff`, `mypy`, `tsc`, `eslint`.
- **Failed (code defects):** `0` after Phase 7 fixes.
- **Blocked (sandbox network isolation):** `9` live PostgreSQL integration tests, `npm audit`.

## 3. Functional Areas Verified

- **Authentication & RBAC:** Registration, login, logout, password hashing (`scrypt`), cookie attributes, admin login rate limiting (`429`), RBAC enforcement, session revocation helper behavior.
- **Cases & Ownership (IDOR):** Case creation, listing, detail, updates, events, cross-user isolation (`test_full_user_journey_and_idor_isolation`).
- **Evidence & Document Processing:** Upload validation (size, extension, MIME, magic bytes, `content_base64` max length `7_000_000`), download headers (`Cache-Control: private, no-store`, `X-Content-Type-Options: nosniff`), worker idempotency, missing-file safe failure, bounded PDF FlateDecode decompression, malformed zlib handling.
- **LLM & Knowledge Safety:** Prompt-injection sanitization, prohibited-claim rejection (`test_llm_safety_sanitization_and_prohibited_claims`).
- **Admin Workspace Alignment:**
  - All 4 admin client components (`admin-categories-manager.tsx`, `admin-sources-manager.tsx`, `admin-rules-manager.tsx`, `admin-content-manager.tsx`) migrated to `/api/v1/admin/*`.
  - All 9 admin SSR pages migrated from `readStore()` to `fetchFastApiSSR(...)`.
  - Confirmed zero remaining frontend callers of legacy `/api/*` routes (outside `/api/v1/*`).
  - `/app/guides/page.tsx` inspected and intentionally left unchanged because no public/user `/api/v1/knowledge-sources` endpoint exists yet.

## 4. Host Commands for Blocked Checks (Windows PowerShell 5.1)

```powershell
# Run full pytest suite including 9 live PostgreSQL integration tests against theervu_dev:
uv run --project services/api pytest services/api/tests -v

# Run npm production dependency vulnerability audit:
npm audit --prefix apps/web --omit=dev
```
