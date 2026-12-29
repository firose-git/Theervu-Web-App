# THEERVU — Phase 8 Risk and Readiness Register

**Date:** 2026-12-29  
**Baseline Commit:** `f18196f`

| Risk | Likelihood | Impact | Severity | Existing Controls | Required Mitigation | Owner | Status | Pilot Impact |
|---|---|---|---|---|---|---|---|---|
| Exposed dev credentials reused | Medium | Critical | **Critical** | `.env` gitignored; rotation checklist created | Rotate DB password, `ADMIN_PASSWORD`, `SESSION_SECRET` locally | Project owner | Open | **Blocker** |
| Missing HTTPS / prod env | Medium | Critical | **Critical** | Fail-closed `Secure` cookies & HSTS when `APP_ENV=production` | Deploy behind TLS with `APP_ENV=production` | Ops / Owner | Open | **Blocker** |
| Placeholder `/privacy`, `/terms`, `/contact` | High | High | **High** | Notice placeholders identified | Publish legally reviewed notices & verified support channel | Owner / Legal | Open | **Blocker** |
| Automated backups & restore untested | Medium | High | **High** | Manual procedure documented | Configure scheduled `pg_dump` + evidence backup + isolated restore drill | Ops / Owner | Open | **Blocker** |
| No uptime/error monitoring | Medium | Medium | **Medium** | `/health/live`, `/health/ready`, JSON logs, `X-Correlation-ID` | Set up uptime probe & alert contact | Ops / Owner | Open | **Blocker (before real users)** |
| No OCR for images/scanned PDFs | High | Medium | **Medium** | Safe `ocr_unavailable`/`ocr_required` fallback; no external send | Clearly notify users OR install local Tesseract (`eng`+`tam`) | Product / Dev | Accepted w/ notice | Non-blocker if disclosed |
| No malware scanning (ClamAV) | Low | High | **High** | Magic bytes, 5 MB limit, UUID keys, `attachment` + `nosniff`, owner-only | Restrict pilot to invited users; add ClamAV before public uploads | Ops / Sec | Open | Mitigated for invited pilot |
| In-memory rate limiting (multi-worker) | Low | Medium | **Medium** | Thread-safe limiter w/ pruning | Run 1 API worker during pilot or deploy Redis | Dev / Ops | Mitigated (1 worker) | Non-blocker for pilot |
| `env-super-admin` stateless token | Low | Medium | **Medium** | 24h expiry, HttpOnly/Secure cookie, rate-limited login | Rotate `SESSION_SECRET` if compromised; prefer DB-backed staff accounts | Sec / Owner | Accepted risk | Non-blocker |
| Outdated/unverified knowledge sources | Low | High | **High** | Expiration filtering (`review_by=2027-06-26`), abstention | Scheduled human review of all published sources | Content / Legal | Monitored | Non-blocker (ongoing) |
| Unsupported issue categories | Medium | Low | **Low** | Abstention & explicit `/supported-issues` scope | Maintain clear category boundaries in onboarding | Product | Controlled | Non-blocker |
| Incorrect extracted facts | Medium | Medium | **Medium** | Candidate vs confirmed separation; explicit user confirmation | Clear UI wording in pilot | UX / Product | Controlled | Non-blocker |
| Cross-user data access (IDOR) | Low | Critical | **Critical** | Server-side owner checks; automated IDOR tests | Maintain regression suite on every change | Dev / Sec | Controlled | Verified |
| `/app/guides` reads legacy JSON store | Low | Low | **Low** | Read-only display of seeded sources | Add public/user `/api/v1/knowledge-sources` endpoint in follow-up | Dev | Open | Non-blocker |
| External LLM/OCR privacy leak | Very low | Critical | **Critical** | `LLM_PROVIDER=none`, `OCR_PROVIDER=none` | Keep disabled until approved privacy design | Owner / Sec | Controlled | Verified |
| Database / worker outage | Low | High | **High** | `/health/ready` (`503`), `pool_pre_ping=True`, idempotent worker | Monitoring + backup/restore runbook | Ops | Open | Blocker until monitored |
