# THEERVU — Phase 8 Pilot Test Strategy

**Date:** 2026-12-29  
**Baseline Commit:** `f18196f`

## 1. Scope

Validate pilot readiness across functional workflows, security boundaries, bilingual usability, and operational reliability using **synthetic test data only**. Never use real personal evidence in development or automated testing.

## 2. Test Domains

1. **Functional:** Registration, login/logout, case CRUD, evidence upload/download/delete, extraction job tracking, candidate vs confirmed facts, guidance/RAG with abstention, draft creation/versioning, notifications, admin RBAC/governance.
2. **Security:** IDOR isolation (User A vs User B), admin privilege boundaries, invalid/oversized/mismatched uploads, PDF decompression bounds, session revocation, admin login rate limiting (`429`), security headers, fail-closed prod cookies, error sanitization.
3. **Usability & Accessibility:** English & Tamil switching, keyboard navigation, focus visibility, form labels/errors, responsive layout, clarity of pilot limitations and next steps.
4. **Reliability:** Health/readiness checks, restart behavior, DB connectivity loss (`503`), missing evidence file handling, idempotent worker replay, isolated backup restore drill.

## 3. Controlled Execution Gate

External participant testing begins **only** after:
- Pilot scope, cohort size, and hosting option are approved.
- `/privacy`, `/terms`, and `/contact` are finalized.
- Credentials are rotated and HTTPS is enabled (`APP_ENV=production`).
- Automated backups and isolated restore drill are verified.
- Monitoring/support channel is active.
- Explicit human GO approval is granted.
