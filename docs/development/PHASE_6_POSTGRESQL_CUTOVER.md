# THEERVU Phase 6 – PostgreSQL Migration & Backend Cutover Status

**Updated:** 2026-12-28

## 1. Migration Review & Safety Gate
- **Target database:** `theervu_dev` on `127.0.0.1:5432` (PostgreSQL `17.10`, role `theervu_app`).
- **Safety gate:** Verified `theervu_dev` was empty (`0` tables), `mehfil-db` was untouched, and `0001_initial_schema.py` matched all **37** registered SQLAlchemy models (`38` foreign keys, `32` explicit indexes, `37` rollback `drop_table` statements, no destructive or unrelated SQL).
- **Applied:** `uv run --project services/api alembic upgrade head` → `0001_initial_schema (head)`.
- **Verified schema:** `37` domain tables + `alembic_version` (`38` total), `38` foreign keys, `87` PostgreSQL indexes.
- **Health endpoint:** `/health/ready` executes `SELECT 1` and returns `200 OK` with `{"persistence_mode": "postgresql", "database": "connected"}`.

## 2. Admin Authentication Configuration
- **Frontend (`apps/web/.env.local`):** Holds `ADMIN_EMAIL`, `ADMIN_PASSWORD`, and `SESSION_SECRET` (server-side only; never prefixed with `NEXT_PUBLIC_`). Currently used by Next.js `/api/admin/auth/login`.
- **Backend (root `.env`):** `ADMIN_EMAIL` and `ADMIN_PASSWORD` are currently empty. `services/api/src/theervu/api/routes/admin_routes.py` validates env-configured Super Admin credentials via `verify_env_admin_credentials()` and issues `HttpOnly`, `SameSite=Lax` signed cookies (`theervu_admin_session`).
- **Recommendation:** Set `ADMIN_EMAIL` and `ADMIN_PASSWORD` in root `.env` (server-side only) before switching the frontend `/admin/login` page to `/api/v1/admin/auth/login`.

## 3. Router Cutover Status

| Router | Current Persistence | Target PostgreSQL Models | Cutover Status |
| --- | --- | --- | --- |
| `auth_routes` | `LocalRelationalRepository` (SQLite) | `identity_users`, `identity_user_profiles`, `identity_roles`, `identity_user_roles`, `identity_authentication_sessions`, `identity_guest_sessions`, `identity_password_reset_tokens` | Pending `AsyncSession` port |
| `cases_routes` | `LocalRelationalRepository` (SQLite) | `case_records`, `case_events`, `case_intake_details`, `case_parties`, `case_status_history`, `extracted_facts` | Pending `AsyncSession` port |
| `evidence_routes` | `LocalRelationalRepository` (SQLite) | `evidence_files`, `evidence_processing_jobs`, `extracted_facts` | Pending `AsyncSession` port |
| `resolution_routes` | `LocalRelationalRepository` (SQLite) | `resolution_action_plans`, `resolution_rule_executions`, `resolution_complaint_drafts`, `resolution_complaint_draft_versions`, `knowledge_sources`, `knowledge_rules` | Pending `AsyncSession` port |
| `chatbot_routes` | `LocalRelationalRepository` (SQLite) | `chat_conversations`, `chat_messages`, `chat_message_sources`, `ai_processing_records` | Pending `AsyncSession` port |
| `notifications_routes` | `LocalRelationalRepository` (SQLite) | `operations_notifications` | Pending `AsyncSession` port |
| `admin_routes` | `LocalRelationalRepository` (SQLite) | `classification_issue_categories`, `knowledge_*`, `operations_audit_logs`, `operations_system_settings`, `operations_user_feedback` | Pending `AsyncSession` port |

## 4. Local JSON & Evidence Preservation
- `apps/web/.data/theervu-store.json` (11,642 bytes: 1 user, 1 case, 1 document, 2 notifications, 23 audit logs, 6 categories, 3 knowledge sources, 3 resolution rules) and `apps/web/.data/uploads/DOC-3C3D343D.jpg` (158,095 bytes) are preserved intact.
- `mehfil-db` was never accessed or modified.
