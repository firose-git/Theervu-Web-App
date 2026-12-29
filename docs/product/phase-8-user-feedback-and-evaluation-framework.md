# THEERVU — Phase 8 User Feedback and Evaluation Framework

**Date:** 2026-12-29  
**Pilot Data Collected:** **None yet** *(pending pilot authorisation and launch).*

## 1. Feedback Collection Areas

Collect structured feedback (with explicit consent and minimal personal data) on:
- Ease of registration and first-time navigation.
- Problem-description intake clarity.
- Evidence upload experience (including clarity of non-OCR pilot limitation).
- Understanding of candidate vs confirmed extracted facts.
- Relevance, accuracy, and trustworthiness of cited resolution guidance.
- Usefulness of editable complaint drafts and version history.
- Naturalness and clarity of Tamil and English text.
- Speed, reliability, and error recovery.
- Overall confidence in next steps.

*(Existing case feedback endpoint `POST /api/v1/cases/{case_id}/feedback` submits entries to the admin moderation queue `operations_user_feedback` as `pending`.)*

## 2. Evaluation Metrics Framework (Values Pending Real Pilot)

| Metric | Definition | Current Value |
|---|---|---|
| Registration completion | % of invited users completing signup | Pending |
| Case creation completion | % of registered users creating ≥1 case | Pending |
| Evidence upload success | % of upload attempts succeeding | Pending |
| Fact review completion | % of cases with ≥1 confirmed fact | Pending |
| Guidance comprehension | Self-reported clarity rating (1–5) | Pending |
| Draft preparation rate | % of cases generating a complaint draft | Pending |
| Error rate | Server `5xx` / total requests | Pending |
| Median processing time | Upload-to-extraction latency | Pending |
| User satisfaction | Post-task rating (1–5) | Pending |
| Support requests | Number & category of pilot tickets | Pending |

## 3. Analysis Separation Rule

Once real pilot data arrives, separate every report entry into:
1. Observed evidence
2. User-reported feedback
3. Technical measurements
4. Team interpretation
5. Recommendations

## 4. Improvement Backlog Template

| Issue | Evidence | Severity | Impact | Priority | Recommended Action | Dependencies | Status |
|---|---|---|---|---|---|---|---|
| *(Populate only from real pilot findings)* | — | — | — | — | — | — | Pending |
