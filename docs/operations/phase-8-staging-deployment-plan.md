# THEERVU — Phase 8 Staging Deployment Plan

**Date:** 2026-12-30  
**Scope:** Controlled staging deployment procedure (separate from dev `theervu_dev`, no real user data, no public pilot launch).  
**Inspection method:** Based on verified `infra/docker/*` scaffolding, `alembic/versions/0001_initial_schema.py`, and FastAPI/Next.js configuration.  
**Status:** **Plan only — NOT deployed.**

---

## Prerequisites / Blockers Before Execution
1. Fix confirmed `infra/docker/*` defects (root `.dockerignore`, `API_BACKEND_ORIGIN` build arg, non-root users, dedicated `.env.staging`, resource limits, log rotation).
2. Confirm hosting provider, budget, and staging domain/URL.
3. Verify Docker Engine works on the target Linux staging host.

## Step-by-Step Staging Sequence
1. **Provision host:** Isolated India-region Linux VPS (Docker Engine + Compose plugin, firewall allowing only `22`, `80`, `443`).
2. **DNS & TLS:** Point staging hostname (e.g., `staging.<approved-domain>`) to VPS IP; copy `Caddyfile.example` to `Caddyfile` with the real hostname so Caddy auto-provisions TLS.
3. **Environment setup:** Create host-only `.env.staging` (outside Git, `chmod 600`) with fresh staging-only credentials (`POSTGRES_PASSWORD`, `DATABASE_URL` pointing to `postgres:5432/theervu_staging`, `SESSION_SECRET`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `APP_ENV=production`, `CORS_ORIGINS=https://staging.<domain>`, `LLM_PROVIDER=none`, `OCR_PROVIDER=none`).
4. **Provision database:** Start `postgres` service first; verify health (`pg_isready`).
5. **Apply migrations (staging DB ONLY):** Run `uv run --project services/api alembic upgrade head` targeting `theervu_staging`; verify `alembic_version`.
6. **Deploy API:** Build and start `api` (`--workers 1`); verify `GET /health/live` and `GET /health/ready` (`200`, `database: connected`).
7. **Deploy frontend:** Build `web` with `API_BACKEND_ORIGIN=http://api:8000` and start; verify SSR pages return `200`.
8. **Reverse proxy & HTTPS:** Start `caddy`; verify HTTPS redirect, TLS certificate, and security headers (`HSTS`, `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`).
9. **Smoke & admin verification:** Test separate admin login, synthetic test-user signup/login, case creation, `.txt`/digital `.pdf` upload & download (`nosniff`), fact confirmation, guidance/RAG, draft versioning, logout revocation (`401`).
10. **Backup & monitoring verification:** Run a staging `pg_dump`, verify non-empty custom-format dump, test restore into a temporary DB, and attach uptime probes on `/health/ready`.
11. **Rollback procedure:** Pin previous Docker image tag / Git commit, redeploy previous containers, restore staging DB from pre-deploy dump only if a migration failed.

## Risks & Outstanding Decisions
- Hosting provider selection and staging domain approval required from project owner.
- Do not load real personal evidence or invite pilot participants into staging.
