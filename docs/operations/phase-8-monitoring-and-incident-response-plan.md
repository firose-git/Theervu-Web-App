# THEERVU — Phase 8 Monitoring and Incident Response Plan

**Date:** 2026-12-29  
**Baseline Commit:** `f18196f`  
**Status:** Operational runbook prepared *(external alerting/uptime monitoring not yet provisioned)*.

## 1. Existing Observability Hooks

- **Liveness:** `GET /health/live` → `200 OK`.
- **Readiness:** `GET /health/ready` → `200 OK` (`database: connected`) or `503` (`database: unreachable`).
- **Structured JSON logging:** Configured in `logging_config.py` with `X-Correlation-ID` on every request/response and sanitized exception handlers (no passwords, tokens, secrets, or raw evidence logged).
- **Audit trail:** Security/auth/admin actions written to `operations_audit_logs`.

## 2. Signals to Monitor During Pilot (Free / Self-Hosted First)

| Signal | Threshold / Trigger | Action |
|---|---|---|
| `GET /health/live` or frontend `/` | 2 consecutive failures | Restart service; check logs |
| `GET /health/ready` | `503` (`database: unreachable`) | Verify PostgreSQL service & connection pool |
| HTTP `5xx` error rate | Any spike or recurring `correlation_id` | Inspect structured logs; check rollback need |
| Repeated `401` / `429` on `/admin/auth/login` | Sustained burst | Review `operations_audit_logs`; block offending IP at reverse proxy |
| Evidence upload / extraction failures | Repeated `STORED_FILE_MISSING` or `failed` | Check disk space, permissions, `EVIDENCE_STORAGE_DIR` |
| Backup job | Missed or non-zero exit | Re-run manual `pg_dump`; escalate immediately |

## 3. Incident Response Procedure

1. **Detect & Triage:** Record UTC time, affected endpoint/page, and `X-Correlation-ID`.
2. **Classify Severity:**
   - **SEV-1 (Critical):** Suspected data leak, cross-user access (IDOR), credential exposure, total outage.
   - **SEV-2 (High):** Auth failure, DB outage, backup failure, admin panel down.
   - **SEV-3 (Medium/Low):** UI glitch, single failed extraction, minor copy defect.
3. **Contain:** For SEV-1, take affected service offline or revoke sessions by rotating `SESSION_SECRET`. Preserve logs and audit entries.
4. **Recover:** Fix or roll back to last verified Git commit/release. Verify `GET /health/ready`.
5. **Communicate:** Notify affected pilot participants transparently if personal data or service availability was impacted.
6. **Post-Incident Review:** Record root cause, timeline, fix, and regression test.

## 4. Operational Runbook — Common Scenarios

- **API restart:** Restart Uvicorn/FastAPI process; probe `GET /health/ready`.
- **PostgreSQL outage:** Check PostgreSQL service status and disk space; do not reset/drop DB; confirm `alembic_version` on recovery.
- **Multi-worker rate limiting note:** Current `SlidingWindowRateLimiter` is in-memory per process. For pilot, run **1 API worker** or deploy **Redis-backed rate limiting** before scaling horizontally.
- **User support:** Pilot users submit issues via the verified `/contact` channel (never asking users to send passwords or raw sensitive evidence by email).
