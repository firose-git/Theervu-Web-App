# THEERVU — Phase 8 Final Pre-Deployment Readiness Report

**Date:** 2026-12-30  
**Scope:** Final pre-deployment review and staging preparation for THEERVU (`main` at `90f9e7f`).  
**Inspection method:** Read-only inspection of Git state, Docker CLI/daemon availability, `infra/docker/*` templates, `apps/web/src/messages/{en,ta}.json`, `scripts/maintenance/backup_theervu_postgres.ps1`, and prior verified test/audit evidence.  
**Decision:** **CONDITIONAL GO (for Staging only — NOT Production, NOT Pilot Launch)**

---

## 1. Repository & GitHub Status (Verified)
- **Root:** `C:\Users\HP\Desktop\THEERVU App`
- **Branch:** `main` (synchronized with `origin/main` at `90f9e7f`)
- **Remote:** `https://github.com/firose-git/Theervu-Web-App.git`
- **Working tree:** Clean prior to creating this report package.
- **Expected deployment files present:**
  - `infra/docker/Dockerfile.api`
  - `infra/docker/Dockerfile.web`
  - `infra/docker/docker-compose.pilot.yml`
  - `infra/docker/Caddyfile.example`
  - `scripts/maintenance/backup_theervu_postgres.ps1`

## 2. Product & Multilingual Findings (Verified)
- Public pilot notices (`/privacy`, `/terms`, `/contact`) are updated for the controlled pilot, but **formal legal review** and a **verified public support email/channel** are still pending.
- `apps/web/src/messages/en.json` and `ta.json` share matching keys (`brand`, `tagline`, `navigation` — 8 strings each). Backend rules/chatbot/RAG support Tamil & English content, **but complete UI translation across every form, validation message, error message, and public page is not yet verified/complete**.
- AI/OCR configuration remains safe for pilot: `LLM_PROVIDER=none`, `OCR_PROVIDER=none`. Digital PDF/text extraction works; image & scanned-PDF OCR safely returns `ocr_unavailable`/`ocr_required`.
- `/app/guides/page.tsx` still reads `readStore()` (legacy JSON store) pending a public/user `/api/v1/knowledge-sources` endpoint.

## 3. Test & Security Status
- **Verified on commit `90f9e7f` (this session / prior turn):** `tsc --noEmit` PASS, `eslint .` PASS, `next build` PASS (`62/62` routes).
- **Previously reported (Windows host, Phase 7 closure — not re-run inside sandbox):** `82 passed` backend tests (incl. PostgreSQL integration tests), `ruff` PASS, `mypy` PASS, `npm audit --omit=dev` PASS (`0 vulnerabilities`).
- **Re-verified inside sandbox (Phase 8):** `69 passed` unit + `4 passed` non-PG integration tests.

## 4. Confirmed Deployment Infrastructure Defects / Blockers
1. **No root `.dockerignore` (`High`):** Building from repo root risks copying `.env`, `.env.local`, `.data/`, backups, `.git/`, `node_modules/`, and `.venv/` into image layers/build context.
2. **`API_BACKEND_ORIGIN` missing at build time in `Dockerfile.web` (`High`):** `apps/web/next.config.ts` evaluates `API_BACKEND_ORIGIN` at build time for `rewrites()`. Passing it only at runtime in `docker-compose.pilot.yml` leaves the baked rewrite pointing to `http://127.0.0.1:8000` (note: Caddy handles `/api/v1/*` directly when traffic goes through Caddy, so SSR/direct calls need `API_BACKEND_ORIGIN` too).
3. **Containers run as `root` (`Medium`):** Both `Dockerfile.api` and `Dockerfile.web` lack a non-root `USER`.
4. **Docker daemon not reachable (`Blocker for local image build test`):** Docker CLI `27.4.0` is installed, but `//./pipe/docker_engine` was not running/accessible during inspection.
5. **Compose operational gaps (`Medium`):**
   - `api` uses `../../.env` instead of a dedicated `.env.staging` / `.env.pilot` file.
   - No explicit `DATABASE_URL` override for `postgres:5432` service hostname.
   - No container resource limits (`mem_limit` / `cpus`) or log rotation (`max-size`).
   - `caddy` mounts `./Caddyfile.example` with placeholder domain `pilot.example.org`.
   - No automated `alembic upgrade head` step documented/automated before API launch.

## 5. Recommendations & Required Approvals
1. Approve adding a root `.dockerignore` and fixing `Dockerfile.api`, `Dockerfile.web`, and `docker-compose.pilot.yml` before running staging Docker builds.
2. Approve hosting option, domain/staging URL, and budget.
3. Rotate credentials on staging/pilot host and complete legal review of `/privacy` and `/terms`.
4. Do **not** start Phase 9 or invite real pilot participants until staging is verified and launch blockers are cleared.
