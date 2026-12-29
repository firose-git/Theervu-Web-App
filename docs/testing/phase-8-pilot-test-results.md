# THEERVU — Phase 8 Pilot Test Results

**Date:** 2026-12-29  
**Baseline Commit:** `f18196f`  
**Pilot Participant Testing:** **NOT YET EXECUTED** *(no real participants onboarded).*

## 1. Phase 8 Automated Verification Results

| Check | Command | Sandbox Result | Host Windows PowerShell Status |
|---|---|---|---|
| Backend lint | `uv run --project services/api ruff check services/api/src services/api/tests services/worker/src` | **PASS** (exit 0) | Verified |
| Backend typecheck | `uv run --project services/api mypy services/api/src` | **PASS** (exit 0, 56 source files) | Verified |
| Backend unit tests | `uv run --project services/api pytest services/api/tests/unit -v` | **PASS** (`69 passed, 1 warning`) | Included in host 82/82 PASS |
| Non-PG integration tests | `uv run --project services/api pytest ... -k "not postgresql" -v` | **PASS** (`4 passed, 1 deselected, 1 warning`) | Included in host 82/82 PASS |
| Full backend + PostgreSQL integration tests | `uv run --project services/api pytest services/api/tests -v` | *Blocked in sandbox* (`127.0.0.1:5432` isolated) | **PASS (`82 passed`, incl. live PG integration tests)** |
| Frontend typecheck | `npm --prefix apps/web run typecheck` | **PASS** (exit 0) | Verified |
| Frontend lint | `npm --prefix apps/web run lint` | **PASS** (exit 0) | Verified |
| Frontend production build | `npm --prefix apps/web run build` | **PASS** (`62/62` routes, exit 0) | Verified |
| Production dependency audit | `npm audit --prefix apps/web --omit=dev` | *Blocked in sandbox* (`registry.npmjs.org` isolated) | **PASS (`0 vulnerabilities`)** |

*Note:* `82/82` backend tests and `0 vulnerabilities` in `npm audit` are **verified overall** via the Windows host results; they are only blocked inside Antigravity's network-isolated sandbox.

*Deprecation warning:* `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead.` — non-failing maintenance item.

## 2. Host Re-Verification Commands (Windows PowerShell 5.1)

```powershell
uv run --project services/api pytest services/api/tests -v
npm audit --prefix apps/web --omit=dev
npm --prefix apps/web run build
```

## 3. Manual / Controlled Pilot Test Results

- **Status:** Pending pilot deployment & authorisation.
- **No synthetic or fabricated participant results are recorded here.**
