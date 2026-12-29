# THEERVU — Phase 8 Staging Test Plan

**Date:** 2026-12-30  
**Scope:** Acceptance tests to execute on the **isolated staging environment** after staging deployment is approved (synthetic data only — zero real user evidence).  
**Status:** Ready to execute once staging host is provisioned.

---

## 1. Infrastructure & TLS Checks
- [ ] `GET https://staging.<domain>/health/live` → `200 OK`
- [ ] `GET https://staging.<domain>/health/ready` → `200 OK`, `database: connected`
- [ ] HTTP `http://staging.<domain>` redirects to HTTPS.
- [ ] Security headers present: `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`.
- [ ] `/docs`, `/redoc`, and `/openapi.json` return `404` (`APP_ENV=production`).
- [ ] Database port `5432` unreachable from external internet.

## 2. Authentication, Session & RBAC Tests
- [ ] Register User A & User B with synthetic accounts.
- [ ] Verify session cookies carry `HttpOnly`, `SameSite=Lax`, and `Secure`.
- [ ] Verify logout revokes User A's session token (subsequent request returns `401`).
- [ ] Verify repeated failed `/api/v1/admin/auth/login` attempts return `429`.
- [ ] Verify normal user cannot access `/api/v1/admin/*` (`401`/`403`).

## 3. Functional & IDOR Smoke Tests
- [ ] User A creates case, uploads `.txt` and digital `.pdf`, confirms candidate fact, generates guidance/RAG, creates & edits draft (version 2 preserves version 1), receives notification.
- [ ] User A downloads own evidence and receives `Cache-Control: private, no-store` and `X-Content-Type-Options: nosniff`.
- [ ] User B receives `404` attempting to read/update User A's case, evidence, facts, or draft.
- [ ] Image upload (`.png`/`.jpg`) stores safely and honestly reports `ocr_unavailable` (no external send).
- [ ] Admin logs into `/admin`, views dashboard/cases/sources/rules/categories/audit logs without legacy JSON errors.

## 4. Backup & Rollback Drill (Staging DB Only)
- [ ] Create `theervu_staging` backup via `pg_dump -F c`.
- [ ] Restore into temporary `theervu_restore_test`, verify `alembic_version` and table counts, then drop only `theervu_restore_test`.
- [ ] Verify rollback to previous container image tag restores `/health/ready`.
