# THEERVU — Phase 8 Backup and Recovery Verification

**Date:** 2026-12-29  
**Baseline Commit:** `f18196f`

## 1. Honest Status Distinction

| Item | Status | Evidence |
|---|---|---|
| Documented backup procedure | **Completed** | See [phase-7-backup-recovery-plan.md](file:///c:/Users/HP/Desktop/THEERVU%20App/docs/operations/phase-7-backup-recovery-plan.md) |
| Legacy JSON store local backup (`apps/web/.data/backup-20261228/`) | **Preserved** | Intact; untouched |
| Automated scheduled PostgreSQL backups (`pg_dump` / WAL) | **Not configured** | Local dev host only; configure on pilot host |
| Encrypted off-host evidence storage backups | **Not configured** | Configure on pilot host before real user data |
| Isolated restore drill (`theervu_restore_test`) | **Pending** | Must be executed on host before pilot GO |

*(No restore commands were run against `theervu_dev`, and `mehfil-db` was never accessed.)*

## 2. Proposed Pilot Recovery Objectives (Awaiting Approval)

- **RPO (Recovery Point Objective):** ≤ 24 hours (daily automated `pg_dump -Fc` + daily evidence sync).
- **RTO (Recovery Time Objective):** ≤ 4 hours for controlled pilot recovery.
- **Retention:** 30 daily backups, 12 monthly archives (align with final privacy policy).

## 3. Host-Side Isolated Recovery Test Plan (PowerShell 5.1)

Run **only** against a temporary database (`theervu_restore_test`), never over `theervu_dev`:

```powershell
# 1. Create a timestamped logical backup of theervu_dev (never commit .dump files):
pg_dump -h 127.0.0.1 -p 5432 -U theervu_app -F c -f "theervu_backup_$(Get-Date -Format yyyyMMdd-HHmmss).dump" theervu_dev

# 2. Create a separate temporary database (requires DB admin role):
createdb -h 127.0.0.1 -p 5432 -U postgres theervu_restore_test

# 3. Restore into the temporary database only:
pg_restore --no-owner -h 127.0.0.1 -p 5432 -U postgres -d theervu_restore_test <backup_file.dump>

# 4. Verify table count and alembic_version, then drop ONLY the temporary test DB:
psql -h 127.0.0.1 -p 5432 -U postgres -d theervu_restore_test -c "SELECT version_num FROM alembic_version;"
dropdb -h 127.0.0.1 -p 5432 -U postgres theervu_restore_test
```

## 4. Recovery Ownership

- Designate one primary operator and one backup operator before pilot launch.
- Backup failures must trigger an immediate operational alert and block new feature deployments until resolved.

## 5. Pre-Deployment Script Audit (2026-12-30)

Reviewed [backup_theervu_postgres.ps1](file:///c:/Users/HP/Desktop/THEERVU%20App/scripts/maintenance/backup_theervu_postgres.ps1):
- **Verified controls:** Refuses `mehfil-db`; verifies `pg_dump` exists; refuses to overwrite an existing output file; uses PostgreSQL custom format (`-F c`); checks `$LASTEXITCODE`; passes no plaintext password on the command line (uses `PGPASSWORD` env / `.pgpass`).
- **Recommended hardening (low risk, awaiting approval):**
  1. Enforce an explicit allowlist regex (e.g., `^theervu_`) in addition to denying `mehfil-db`.
  2. Assert output dump file exists and is non-empty (`(Get-Item $outFile).Length -gt 0`).
  3. Add a scheduled off-host encrypted sync step and retention pruning on the pilot Linux host.
- **No production or development backup/restore command was executed during this review.**
