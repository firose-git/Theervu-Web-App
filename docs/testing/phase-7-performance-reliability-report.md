# THEERVU — Phase 7 Performance and Reliability Report

**Date:** 2026-12-29  
**Phase:** Phase 7 — Testing and Security

## 1. Test Execution Timing Measurements

| Suite | Tests | Observed Duration |
|---|---|---|
| Backend unit tests (`services/api/tests/unit`) | 69 | `4.66s` |
| Isolated integration tests (SQLite + TestClient) | 4 | `6.86s` |
| Frontend `eslint .` | Full `apps/web` | `~29s` |
| Frontend `next build` (Turbopack compile) | App Router | `~4.7s` compile |

## 2. Resource & Reliability Hardening Verified

- **PDF decompression memory bound:** `_extract_pdf_text_builtin` now caps decompressed stream size at `2,000,000` bytes per stream and skips malformed zlib streams safely.
- **Upload payload memory bound:** `EvidenceUploadPayload.content_base64` rejects payloads exceeding `7,000,000` characters at validation time before base64 decoding.
- **Rate limiter memory bound:** `SlidingWindowRateLimiter` now prunes stale/empty keys when bucket count reaches `max_buckets` (`2048` default) and guards bucket mutations with `threading.Lock`.
- **Database pooling:** `create_database_engine` uses `pool_pre_ping=True` to avoid stale connection failures.

## 3. Known Bottlenecks & Scaling Recommendations

1. **In-memory rate limiting:** Single-process only; deploy Redis-backed rate limiting before scaling to multiple API workers.
2. **Base64 evidence upload:** Encodes files (~33% overhead) in JSON request bodies; acceptable for the 5 MB pilot limit, consider streaming `multipart/form-data` if larger files are introduced later.
3. **Synchronous extraction in request path:** Digital PDF/text extraction runs inline during upload; move to Celery/Redis worker queue when concurrent upload volume increases.
4. **Load testing:** Multi-user stress testing against live PostgreSQL was not executed in the sandbox and should be run in a dedicated staging environment before pilot expansion.
