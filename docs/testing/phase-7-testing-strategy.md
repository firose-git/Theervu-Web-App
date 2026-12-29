# THEERVU — Phase 7 Testing Strategy

**Date:** 2026-12-29  
**Phase:** Phase 7 — Testing and Security  
**Scope:** Full-stack verification of THEERVU (`apps/web/`, `services/api/`, `services/worker/`) against approved Phases 0–6 requirements and architecture.

## 1. Objectives

1. Verify functional correctness of user, evidence, resolution, chatbot, and administrative workflows.
2. Identify and remediate high- and medium-severity security weaknesses without altering the approved architecture or database schema.
3. Verify frontend/backend API contract alignment against FastAPI `/api/v1/*` and PostgreSQL (`theervu_dev`).
4. Preserve all existing data, backups, `apps/web/.data/`, and the unrelated `mehfil-db` database.
5. Document known environment limitations, blocked checks, remaining risks, and pilot-launch prerequisites.

## 2. Test Categories

| Category | Tools / Method | Scope |
|---|---|---|
| Static analysis (Backend) | `ruff check`, `mypy` | `services/api/src`, `services/api/tests`, `services/worker/src` |
| Static analysis (Frontend) | `tsc --noEmit`, `eslint .` | `apps/web` |
| Unit tests | `pytest services/api/tests/unit` | Config, lifecycle, SQLAlchemy models, logging, exception handling, Phase 7 security controls |
| Integration tests (isolated) | `pytest` (SQLite/TestClient) | End-to-end user journey, IDOR isolation, admin RBAC, worker idempotency, LLM safety |
| Integration tests (PostgreSQL) | `pytest` against `theervu_dev` | Live DB migrations, RAG quality, worker execution, full platform lifecycle |
| Production build | `npm --prefix apps/web run build` | Next.js App Router SSR/client bundling and TypeScript validation |
| Dependency audit | `npm audit --prefix apps/web --omit=dev` | Production npm package advisories (requires registry access) |
| Manual/code security audit | Pattern & source review | Auth, RBAC, cookies, headers, file uploads, PDF decompression, SQL/XSS/CSRF/SSRF, secret exposure |

## 3. Environments & Data Safety

- **Local development host:** Windows 11, PowerShell 5.1, Python 3.13.18 (`.venv`), Node/npm.
- **Database safety:** No database drops, resets, truncations, or schema migrations performed. `mehfil-db` never accessed.
- **Evidence safety:** No private evidence sent to external OCR or LLM providers.
- **Sandbox constraints:** Automated runs executed inside an isolated sandbox without network access to `127.0.0.1:5432` (PostgreSQL) or `registry.npmjs.org` (`npm audit`). Exact PowerShell commands are provided for host execution.

## 4. Exit Criteria

- All static checks pass (`ruff`, `mypy`, `typecheck`, `lint`).
- All unit and isolated integration tests pass, including new Phase 7 security regression tests.
- All verified High/Medium findings are either fixed and retested or explicitly documented with mitigations and approval requirements.
- Frontend production build completes cleanly.
- All seven Phase 7 reports are written with actual, unfabricated evidence.
