"""Phase 7 regression tests for security hardening fixes S1-S6 and O2."""

from __future__ import annotations

import base64
import concurrent.futures
import time
import zlib
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from theervu.api.application import application
from theervu.api.dependencies.auth_dependencies import admin_auth_rate_limiter
from theervu.api.routes.admin_routes import _set_admin_cookie
from theervu.api.routes.auth_routes import _set_user_cookie
from theervu.core.app_config import ApplicationSettings
from theervu.core.local_repository import LocalRelationalRepository
from theervu.core.security import SlidingWindowRateLimiter
from theervu.modules.evidence.extractor import (
    MAX_PDF_DECOMPRESSED_STREAM_BYTES,
    _extract_pdf_text_builtin,
)
from theervu.modules.evidence.storage_adapter import LocalPrivateStorageAdapter


def _build_pdf_with_stream(stream_bytes: bytes) -> bytes:
    return b"%PDF-1.4\n1 0 obj\nstream\n" + stream_bytes + b"\nendstream\nendobj\n%%EOF"


def test_security_headers_attached_on_api_responses() -> None:
    client = TestClient(application)
    res = client.get("/health/live")
    assert res.status_code == 200
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert res.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    # In non-production mode, HSTS should not be emitted.
    assert "Strict-Transport-Security" not in res.headers


def test_hsts_emitted_only_in_production() -> None:
    client = TestClient(application)
    with patch("theervu.api.application.application_settings") as mock_settings:
        mock_settings.environment = "production"
        res = client.get("/health/live")
    assert res.status_code == 200
    assert res.headers.get("Strict-Transport-Security") == "max-age=31536000; includeSubDomains"


def test_production_cookie_secure_flag_fail_closed() -> None:
    from fastapi import Request, Response

    scope = {
        "type": "http",
        "method": "POST",
        "scheme": "http",
        "path": "/api/v1/auth/login",
        "headers": [],
    }
    request = Request(scope)

    prod_settings = ApplicationSettings(APP_ENV="production")
    resp_user = Response()
    resp_admin = Response()
    with (
        patch("theervu.api.routes.auth_routes.application_settings", prod_settings),
        patch("theervu.api.routes.admin_routes.application_settings", prod_settings),
    ):
        _set_user_cookie(resp_user, "tok", request)
        _set_admin_cookie(resp_admin, "tok", request)

    assert "Secure" in resp_user.headers["set-cookie"]
    assert "HttpOnly" in resp_user.headers["set-cookie"]
    assert "Secure" in resp_admin.headers["set-cookie"]
    assert "HttpOnly" in resp_admin.headers["set-cookie"]


def test_admin_login_rate_limiting_returns_429(tmp_path: Path) -> None:
    repo = LocalRelationalRepository(tmp_path / "rate.db")
    old_repo = getattr(application.state, "repository", None)
    old_sf = getattr(application.state, "database_session_factory", None)
    application.state.repository = repo
    application.state.database_session_factory = None
    admin_auth_rate_limiter._buckets.clear()
    try:
        client = TestClient(application)
        statuses = [
            client.post(
                "/api/v1/admin/auth/login",
                json={"email": "attacker@example.com", "password": "WrongPassword1"},
            ).status_code
            for _ in range(22)
        ]
        assert 429 in statuses
        assert statuses[-1] == 429
    finally:
        admin_auth_rate_limiter._buckets.clear()
        application.state.repository = old_repo
        application.state.database_session_factory = old_sf


def test_rate_limiter_thread_safety_and_stale_pruning() -> None:
    limiter = SlidingWindowRateLimiter(max_requests=10, window_seconds=1, max_buckets=5)

    def hit(_: int) -> bool:
        return limiter.allow("shared-client")

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(hit, range(25)))

    assert sum(1 for r in results if r) == 10

    # Fill with stale buckets and trigger pruning after window expires.
    for i in range(6):
        limiter.allow(f"stale-{i}")
    time.sleep(1.05)
    assert limiter.allow("fresh-client") is True
    assert "stale-0" not in limiter._buckets


def test_pdf_builtin_extractor_handles_valid_bomb_and_malformed_streams() -> None:
    # 1. Valid FlateDecode stream
    compressed_ok = zlib.compress(b"BT (Invoice INV-9001 INR 1500) Tj ET")
    text = _extract_pdf_text_builtin(_build_pdf_with_stream(compressed_ok))
    assert "Invoice INV-9001" in text

    # 2. Malformed zlib stream must not raise
    bad_text = _extract_pdf_text_builtin(_build_pdf_with_stream(b"\x78\x9cBAD_ZLIB_DATA"))
    assert isinstance(bad_text, str)

    # 3. Oversized decompression bomb (>2 MB decompressed from small compressed payload)
    bomb_plain = b"A" * (MAX_PDF_DECOMPRESSED_STREAM_BYTES + 1_000_000)
    bomb_compressed = zlib.compress(bomb_plain)
    assert len(bomb_compressed) < 50_000
    bomb_text = _extract_pdf_text_builtin(_build_pdf_with_stream(bomb_compressed))
    assert isinstance(bomb_text, str)


def test_evidence_upload_base64_size_cap_and_download_nosniff(tmp_path: Path) -> None:
    repo = LocalRelationalRepository(tmp_path / "ev.db")
    storage = LocalPrivateStorageAdapter(tmp_path / "storage")
    old_repo = getattr(application.state, "repository", None)
    old_storage = getattr(application.state, "storage", None)
    old_sf = getattr(application.state, "database_session_factory", None)
    application.state.repository = repo
    application.state.storage = storage
    application.state.database_session_factory = None
    try:
        client = TestClient(application)
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Test User",
                "email": "ev-security@example.com",
                "password": "StrongPassword1",
                "confirm_password": "StrongPassword1",
                "preferred_locale": "en",
            },
        )
        assert reg.status_code == 201
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        case_res = client.post(
            "/api/v1/cases",
            headers=headers,
            json={
                "title": "Security upload test case",
                "category": "Refund",
                "description": "Testing oversized base64 rejection and nosniff header.",
                "locale": "en",
            },
        )
        assert case_res.status_code == 201
        case_ref = case_res.json()["case"]["case_reference"]

        oversized = client.post(
            "/api/v1/documents",
            headers=headers,
            json={
                "case_id": case_ref,
                "filename": "big.txt",
                "media_type": "text/plain",
                "content_base64": "A" * 7_000_001,
            },
        )
        assert oversized.status_code == 422

        valid_upload = client.post(
            "/api/v1/documents",
            headers=headers,
            json={
                "case_id": case_ref,
                "filename": "receipt.txt",
                "media_type": "text/plain",
                "content_base64": base64.b64encode(b"Order ID: ORD-1234 Amount INR 999").decode(),
            },
        )
        assert valid_upload.status_code == 201
        doc_id = valid_upload.json()["document"]["id"]

        dl = client.get(f"/api/v1/documents/{doc_id}", headers=headers)
        assert dl.status_code == 200
        assert dl.headers.get("X-Content-Type-Options") == "nosniff"
        assert dl.headers.get("Cache-Control") == "private, no-store"
    finally:
        application.state.repository = old_repo
        application.state.storage = old_storage
        application.state.database_session_factory = old_sf


@pytest.mark.asyncio
async def test_pg_session_revocation_helpers_reject_revoked_and_expired() -> None:
    from datetime import UTC, datetime, timedelta
    from unittest.mock import AsyncMock, MagicMock

    from theervu.modules.identity.auth_repository import is_pg_auth_session_active

    def _mock_session_with_record(record: object | None) -> AsyncMock:
        session = AsyncMock()
        result = MagicMock()
        result.scalar_one_or_none.return_value = record
        session.execute.return_value = result
        return session

    # No DB row -> allowed (stateless fallback)
    assert await is_pg_auth_session_active(_mock_session_with_record(None), token_hash="x")

    # Active DB row -> allowed
    active = MagicMock(revoked_at=None, expires_at=datetime.now(UTC) + timedelta(hours=1))
    assert await is_pg_auth_session_active(_mock_session_with_record(active), token_hash="x")

    # Revoked DB row -> rejected
    revoked = MagicMock(
        revoked_at=datetime.now(UTC),
        expires_at=datetime.now(UTC) + timedelta(hours=1),
    )
    assert not await is_pg_auth_session_active(_mock_session_with_record(revoked), token_hash="x")

    # Expired DB row -> rejected
    expired = MagicMock(revoked_at=None, expires_at=datetime.now(UTC) - timedelta(minutes=1))
    assert not await is_pg_auth_session_active(_mock_session_with_record(expired), token_hash="x")
