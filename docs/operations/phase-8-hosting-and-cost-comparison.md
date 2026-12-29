# THEERVU — Phase 8 Hosting and Cost Comparison

**Date:** 2026-12-30  
**Scope:** Hosting option comparison for controlled Tamil Nadu pilot (no accounts created, no purchases made).  
**Inspection method:** Architectural compatibility review against the approved Next.js + FastAPI + PostgreSQL 17 + private storage + Caddy stack.  
**Cost note:** Exact vendor quotations have **not** been obtained; no invented pricing figures are included. Confirm current provider pricing directly before approval.

---

| Criterion | Option A: India-Region Linux VPS + Docker Compose + Caddy | Option B: Managed PaaS + Managed PostgreSQL |
|---|---|---|
| Architecture fit | **High** — directly runs existing `Dockerfile.api`, `Dockerfile.web`, Postgres 17, and Caddy | **Medium** — may require platform-specific adapters & separate object storage |
| Infrastructure control | High (firewall, DB, persistent evidence volume) | Provider-managed |
| Data residency (India) | Selectable India region (e.g., Mumbai / Bengaluru / Hyderabad) | Depends on provider region availability |
| HTTPS & reverse proxy | Automatic TLS via Caddy | Built-in TLS |
| Backups & snapshots | Automated `pg_dump` + volume snapshots (self-configured) | Managed daily snapshots / optional PITR |
| Maintenance burden | Higher (OS updates, Docker patching, monitoring setup) | Lower (managed runtime & DB patching) |
| Cost predictability | Generally predictable flat monthly VPS cost *(confirm current quote)* | Usage-based tiers; confirm current quote for web + API + DB + storage |
| Rollback & portability | Simple Git/image-tag rollback, zero vendor lock-in | Platform-specific rollback |

## Recommendation
**Investigate Option A (India-region Linux VPS with Docker Compose + Caddy) first** for the controlled pilot because it preserves full control over data residency, private evidence storage, PostgreSQL 17, and the approved modular architecture with minimal vendor lock-in.

## Outstanding Decisions / Approvals Needed
1. Select Option A vs Option B after reviewing current live provider quotes.
2. Approve monthly staging/pilot budget.
3. Approve domain/subdomain name and DNS owner.
4. Confirm minimum vCPU/RAM/disk spec for staging (e.g., 2 vCPU / 4 GB RAM / 40–60 GB SSD as an initial sizing baseline to validate under load).
