# THEERVU — Phase 8 Production Security Checklist

**Date:** 2026-12-30  
**Scope:** Pre-deployment security and privacy gate checklist (no credentials printed or requested in chat).  
**Status:** Code-level controls verified; operational/host-level items remain pending.

---

| # | Prerequisite | Status | Notes / Verification |
|---|---|---|---|
| 1 | Rotate previously exposed credentials (`DATABASE_URL`, `ADMIN_PASSWORD`, `SESSION_SECRET`) | **Pending (User-operated)** | Rotate directly on host/secret manager; never paste in chat |
| 2 | Dedicated `.env.staging` / `.env.pilot` outside Git (`chmod 600`) | **Pending** | Do not mount dev `.env` in staging/prod |
| 3 | Strong random `SESSION_SECRET` (≥32 bytes) | **Pending (rotation)** | Verified fail-closed in prod |
| 4 | Least-privilege PostgreSQL role (no superuser) | **Verified in dev** (`theervu_app`) | Re-verify on staging/prod DB |
| 5 | `APP_ENV=production` | **Pending (host)** | Enables HSTS, `Secure` cookies, disables `/docs`/`/redoc`/`/openapi.json` |
| 6 | HTTPS / TLS enforced | **Pending (host)** | Caddy auto-TLS configured in template |
| 7 | `Secure`, `HttpOnly`, `SameSite=Lax` cookies | **Verified in code** | Unit test PASS |
| 8 | Database port `5432` restricted to private Docker network | **Verified in Compose template** | No public port mapping on `postgres` |
| 9 | Private evidence storage (not publicly served) | **Verified in code** | UUID keys + owner check + `nosniff` |
| 10 | Upload limits & validation (5 MB, magic bytes, `content_base64` cap, PDF zlib bound) | **Verified in code** | Phase 7 unit tests PASS |
| 11 | Automated PostgreSQL & evidence backups | **Pending (host)** | Script template added (`backup_theervu_postgres.ps1`) |
| 12 | Isolated backup restoration test | **Pending (host)** | Run against `theervu_restore_test` only |
| 13 | Uptime/error monitoring & alerting | **Pending (host)** | Hooks ready: `/health/live`, `/health/ready`, `X-Correlation-ID` |
| 14 | Safe error logging (no secrets/raw evidence) | **Verified in code** | Structured JSON logging + sanitized handlers |
| 15 | Incident response & escalation owner | **Pending** | Documented in `phase-8-monitoring-and-incident-response-plan.md` |
| 16 | Data retention & deletion SLA | **Pending (policy)** | `/api/v1/auth/deletion-request` logs auditable request |
| 17 | Legal review of `/privacy` and `/terms` + verified `/contact` | **Pending (legal/owner)** | Pilot-stage drafts live in repo |
| 18 | Admin access restrictions & RBAC (`20/60s` rate limit) | **Verified in code** | Note: `env-super-admin` token is stateless until secret rotation/expiry |
| 19 | Root `.dockerignore` before building Docker images | **Blocker (missing)** | Must add before any `docker build` |
| 20 | Malware scanning (ClamAV) | **Deferred (pilot risk)** | Mitigated by invited cohort + `attachment`/`nosniff`; required before public uploads |

## Safe Local Credential Rotation Procedure (No Values in Chat)
1. Generate new `SESSION_SECRET` locally (e.g., PowerShell `[Convert]::ToBase64String((1..48 | ForEach-Object { Get-Random -Minimum 0 -Maximum 256 }))`).
2. Update PostgreSQL role password directly in `psql` as DB admin and update `DATABASE_URL` in host `.env`.
3. Set a new strong unique `ADMIN_PASSWORD` in host `.env`.
4. Restart API/Web services; verify `/health/ready` (`200`), user login, and admin login.
