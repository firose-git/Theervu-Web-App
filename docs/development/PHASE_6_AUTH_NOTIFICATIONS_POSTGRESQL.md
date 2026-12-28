# THEERVU Phase 6 – Authentication & Notifications Async PostgreSQL Migration

**Updated:** 2026-12-28

## 1. Summary
- Migrated `auth_routes` (`/api/v1/auth/*`) and `notifications_routes` (`/api/v1/notifications`) to asynchronous SQLAlchemy `AsyncSession` against `theervu_dev` (PostgreSQL 17.10).
- Preserved isolated SQLite `LocalRelationalRepository` fallback **only** when `database_session_factory` is `None` (used by isolated unit/e2e test fixtures).

## 2. PostgreSQL Tables Used
- **Authentication:** `identity_users`, `identity_user_profiles`, `identity_authentication_sessions`, `identity_guest_sessions`, `identity_password_reset_tokens`, `operations_audit_logs`, `case_records` (for case count).
- **Notifications:** `operations_notifications`.

## 3. Admin Authentication Decision
- Keep server-side environment-based Super Admin authentication (`ADMIN_EMAIL`, `ADMIN_PASSWORD`, `SESSION_SECRET` in root `.env` / `apps/web/.env.local`), never exposed to `NEXT_PUBLIC_*` browser code.
- **Windows PowerShell 5.1 bootstrap:** Set `ADMIN_EMAIL` and `ADMIN_PASSWORD` in root `.env` (quote `ADMIN_PASSWORD` if it contains `#`).

## 4. Files Created & Modified
- **Created:** `services/api/src/theervu/modules/identity/auth_repository.py`
- **Created:** `services/api/src/theervu/modules/operations/notifications_repository.py`
- **Created:** `services/api/tests/integration/test_auth_notifications_postgresql.py`
- **Modified:** `services/api/src/theervu/api/routes/auth_routes.py`
- **Modified:** `services/api/src/theervu/api/routes/notifications_routes.py`

## 5. Remaining Legacy Dependencies
- The remaining 5 routers (`cases_routes`, `evidence_routes`, `resolution_routes`, `chatbot_routes`, `admin_routes`) still use `LocalRelationalRepository` and will be ported in the next milestones.
- `apps/web/.data/theervu-store.json` and `apps/web/.data/uploads/DOC-3C3D343D.jpg` remain preserved intact.
