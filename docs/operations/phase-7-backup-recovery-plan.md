# THEERVU — Phase 7 Backup and Recovery Plan

**Date:** 2026-12-29  
**Phase:** Phase 7 — Testing and Security  
**Status:** Documented plan *(automated backups and restore drills not yet configured in this local dev environment)*

## 1. Assets Requiring Backup

1. **PostgreSQL database (`theervu_dev` / future production DB):** Contains identity, cases, facts, knowledge sources, rules, drafts, chat history, notifications, and audit logs.
2. **Private evidence storage (`EVIDENCE_STORAGE_DIR`):** User-uploaded supporting documents referenced by opaque UUID `object_key` values.
3. **Environment & configuration templates:** `.env.example` in Git; real secrets stored in a dedicated secret manager (never committed to Git).

*(Existing local artifacts `apps/web/.data/` and `apps/web/.data/backup-20261228/` remain preserved and untouched. `mehfil-db` is out of scope and must never be touched.)*

## 2. Recommended Backup Strategy (Pilot / Production)

- **Database:** Daily automated logical backup (`pg_dump -Fc`) plus WAL archiving if point-in-time recovery is required.
- **Evidence storage:** Daily incremental encrypted backup synced to off-host private object storage with versioning enabled.
- **Retention:** 30 daily backups, 12 monthly archives (adjust to privacy/data-retention policy).
- **Access control & encryption:** Encrypt backups at rest (AES-256) and restrict access to least-privilege operations role.

## 3. Recommended RPO / RTO (Initial Pilot)

- **RPO (Recovery Point Objective):** ≤ 24 hours (tighten to ≤ 1 hour with WAL archiving before public launch).
- **RTO (Recovery Time Objective):** ≤ 4 hours for controlled pilot recovery.

## 4. Manual Backup Command (Windows PowerShell 5.1)

```powershell
# Run locally with PostgreSQL client tools; never commit .dump files to Git:
pg_dump -h 127.0.0.1 -p 5432 -U theervu_app -F c -f "theervu_backup_$(Get-Date -Format yyyyMMdd-HHmmss).dump" theervu_dev
```

## 5. Safe Restore Drill Procedure

1. Never restore over the live `theervu_dev` or production database.
2. Create a separate temporary database (e.g., `theervu_restore_test`).
3. Restore with `pg_restore --no-owner -d theervu_restore_test <backup_file.dump>`.
4. Verify table count, `alembic_version`, row counts, and sample evidence SHA-256 checksums against restored storage.
5. Record drill outcome and drop only the temporary restore-test database when done.
