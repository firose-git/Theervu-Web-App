# THEERVU — Phase 8 Deployment Readiness Report

**Date:** 2026-12-29  
**Baseline Commit:** `f18196f`  
**Deployment Status:** **NOT DEPLOYED** *(preparation and evaluation only; no external infrastructure created or billed).*

## 1. Current Infrastructure State (Verified)

- **Repository manifests (added in Phase 8):**
  - `infra/docker/Dockerfile.api` (FastAPI + uv, single worker for in-memory rate limiting during pilot)
  - `infra/docker/Dockerfile.web` (Next.js production build)
  - `infra/docker/docker-compose.pilot.yml` (Option A pilot template: Postgres 17 + API + Web + Caddy HTTPS)
  - `infra/docker/Caddyfile.example` (TLS reverse proxy with security headers)
  - `scripts/maintenance/backup_theervu_postgres.ps1` (safe, non-destructive `pg_dump` helper refusing `mehfil-db` and refusing overwrites)
- **Database:** Local PostgreSQL 17 (`theervu_dev`, role `theervu_app`), Alembic migration `0001_initial_schema`.
- **Storage:** Local private directory (`EVIDENCE_STORAGE_DIR`).
- **Frontend:** Next.js 16.5.3 (Turbopack) proxying `/api/v1/*` to FastAPI via `API_BACKEND_ORIGIN`.
- **Backend:** FastAPI + Uvicorn (Python 3.13.18, `uv.lock`).
- **Worker:** Python module (`services/worker/`); Redis/Celery optional.

## 2. Deployment Architecture Options (Comparison)

| Option | Security | Maintainability | Data Location / Privacy | Operational Cost | Backup Support | Rollback |
|---|---|---|---|---|---|---|
| **A. Single Linux VM (managed VPS in India region) + Caddy/Nginx HTTPS + Docker Compose + PostgreSQL 17** | High (firewall, private DB, TLS auto-renewal) | High (simple, matches architecture) | Strong (India region control) | Low & predictable | Automated `pg_dump` + encrypted volume snapshots | Tag-based container rollback |
| **B. Managed PaaS (e.g., frontend + API + managed Postgres in India region)** | High | Very high (less OS patching) | Depends on chosen region | Medium | Managed daily snapshots / PITR | Platform release rollback |
| **C. Kubernetes / Microservices** | Complex | Low for pilot team | Good if self-hosted | High | Requires extra tooling | Over-engineered for approved architecture |

**Recommendation (awaiting approval):** Option **A** or **B** in an **India region** (data residency for Tamil Nadu users). Avoid Option C (unnecessary complexity). Do not provision any paid infrastructure without explicit approval.

## 3. Required Production Environment Variables (Templates Only — No Values)

Backend (`.env` / secret manager):
- `APP_ENV=production`
- `DATABASE_URL=postgresql+asyncpg://<user>:<password>@<private_host>:5432/<db>`
- `SESSION_SECRET=<strong_random_secret_min_32_bytes>`
- `ADMIN_EMAIL=<dedicated_admin_email>`
- `ADMIN_PASSWORD=<strong_unique_admin_password>`
- `CORS_ORIGINS=https://<pilot-domain>`
- `EVIDENCE_STORAGE_DIR=<persistent_private_path>`
- `LLM_PROVIDER=none` *(unless privacy-approved)*
- `OCR_PROVIDER=none` *(or `tesseract` once installed)*

Frontend (`apps/web/.env.production` / host env):
- `API_BACKEND_ORIGIN=http://<private_api_host>:8000`
- `NEXT_PUBLIC_API_BASE_URL=/api/v1`

## 4. Pre-Deployment Checklist

- [ ] Approval of hosting option, budget, and India-region data residency.
- [ ] Domain + DNS + TLS (HTTPS) configured.
- [ ] `APP_ENV=production` verified (HSTS, `Secure` cookies, OpenAPI docs disabled).
- [ ] Rotated `DATABASE_URL` password, `ADMIN_PASSWORD`, and `SESSION_SECRET`.
- [ ] Finalized `/privacy`, `/terms`, and `/contact` pages.
- [ ] Alembic `upgrade head` verified against staging DB before pilot launch.
- [ ] `GET /health/ready` returning `200` (`database: connected`).
- [ ] Rollback procedure tested in staging.
