# THEERVU — Phase 8 Pilot Go-Live Checklist

**Date:** 2026-12-30  
**Current Status:** **PENDING — Pilot NOT authorised.** Do not invite real participants until every gate below is signed off.

---

## 1. Scope & Governance Approval
- [ ] Pilot cohort size approved by project owner *(no count assumed)*.
- [ ] Supported issue categories confirmed (defective/damaged products, product not delivered, refund/replacement, warranty/after-sales).
- [ ] Known limitations accepted & disclosed (`LLM_PROVIDER=none`, `OCR_PROVIDER=none`, no ClamAV, no auto-submission, no outcome guarantee).
- [ ] Tamil Nadu (`IN-TN`) pilot boundary confirmed.

## 2. Legal, Privacy & Support Readiness
- [ ] `/privacy` legally reviewed (incl. applicable Indian privacy obligations) and approved.
- [ ] `/terms` legally reviewed and approved.
- [ ] Verified public support contact published on `/contact`.
- [ ] Participant consent wording and data deletion fulfillment process approved.
- [ ] Bilingual English + Tamil onboarding guide reviewed for clarity.

## 3. Technical, Security & Operations Readiness
- [ ] Staging deployment passed all checks in [phase-8-staging-test-plan.md](file:///c:/Users/HP/Desktop/THEERVU%20App/docs/testing/phase-8-staging-test-plan.md).
- [ ] `infra/docker/*` defects resolved (`.dockerignore`, `API_BACKEND_ORIGIN` build arg, non-root users, `.env.pilot`, resource limits, log rotation).
- [ ] Credentials rotated (`DATABASE_URL`, `ADMIN_PASSWORD`, `SESSION_SECRET`).
- [ ] HTTPS active, `APP_ENV=production`, `Secure` cookies verified.
- [ ] Automated backups running + isolated restore drill passed.
- [ ] Uptime/error monitoring active + incident owner assigned.

## 4. Evaluation & Exit Criteria
- [ ] Feedback collection enabled (`POST /api/v1/cases/{case_id}/feedback` + structured survey).
- [ ] Success criteria and pilot stop/pause thresholds approved before Day 1.
- [ ] Explicit human **GO** approval recorded before sending first participant invite.
