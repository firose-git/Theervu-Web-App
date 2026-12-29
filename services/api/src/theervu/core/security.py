"""Server-side security helpers: password hashing, signed sessions, RBAC, and rate limiting."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import secrets
import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Literal

from theervu.core.app_config import ApplicationSettings, application_settings

EMAIL_REGEX = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")

RoleCode = Literal[
    "user",
    "guest",
    "super_admin",
    "content_manager",
    "knowledge_reviewer",
    "support_operator",
]

ROLE_PERMISSIONS: dict[str, set[str]] = {
    "user": {
        "cases:own",
        "evidence:own",
        "drafts:own",
        "chat:own",
    },
    "guest": {
        "cases:own_guest",
        "chat:general",
    },
    "support_operator": {
        "admin:overview",
        "admin:cases:read",
        "admin:cases:status",
        "admin:users:read",
    },
    "content_manager": {
        "admin:overview",
        "admin:content:manage",
        "admin:categories:manage",
        "admin:reviews:moderate",
    },
    "knowledge_reviewer": {
        "admin:overview",
        "admin:knowledge:manage",
        "admin:knowledge:approve",
        "admin:rules:manage",
        "admin:rules:approve",
    },
    "super_admin": {
        "admin:overview",
        "admin:cases:read",
        "admin:cases:status",
        "admin:users:read",
        "admin:content:manage",
        "admin:categories:manage",
        "admin:reviews:moderate",
        "admin:knowledge:manage",
        "admin:knowledge:approve",
        "admin:rules:manage",
        "admin:rules:approve",
        "admin:settings:manage",
        "admin:audit:read",
        "admin:staff:manage",
    },
}

ADMIN_ROLES = {
    "super_admin",
    "content_manager",
    "knowledge_reviewer",
    "support_operator",
}


def validate_email(email: str) -> str:
    """Normalize and validate an email address."""

    cleaned = email.strip().lower()
    if not cleaned or len(cleaned) > 254 or not EMAIL_REGEX.match(cleaned):
        raise ValueError("Enter a valid email address.")
    return cleaned


def validate_password_strength(password: str) -> None:
    """Enforce baseline password complexity rules."""

    if len(password) < 8 or len(password) > 128:
        raise ValueError("Password must be between 8 and 128 characters.")
    if not re.search(r"[a-z]", password):
        raise ValueError("Password must include at least one lowercase letter.")
    if not re.search(r"[A-Z]", password):
        raise ValueError("Password must include at least one uppercase letter.")
    if not re.search(r"[0-9]", password):
        raise ValueError("Password must include at least one number.")


def hash_password(password: str) -> str:
    """Hash a password with scrypt and a random 16-byte salt."""

    salt = secrets.token_hex(16)
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt.encode("utf-8"),
        n=16384,
        r=8,
        p=1,
        dklen=64,
    ).hex()
    return f"scrypt:{salt}:{derived}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored scrypt hash."""

    parts = stored_hash.split(":")
    if len(parts) != 3 or parts[0] != "scrypt":
        return False
    _, salt, expected_hex = parts
    if not salt or not expected_hex:
        return False
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt.encode("utf-8"),
        n=16384,
        r=8,
        p=1,
        dklen=64,
    )
    try:
        expected = bytes.fromhex(expected_hex)
    except ValueError:
        return False
    return len(derived) == len(expected) and hmac.compare_digest(derived, expected)


def hash_token(raw_token: str) -> str:
    """Compute SHA-256 hex digest for reset or guest tokens."""

    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_opaque_token() -> tuple[str, str]:
    """Return (raw_token, sha256_hash)."""

    raw = secrets.token_urlsafe(24)
    return raw, hash_token(raw)


def _get_signing_secret(settings: ApplicationSettings = application_settings) -> bytes:
    if settings.session_secret is not None:
        raw = settings.session_secret.get_secret_value().strip()
        if len(raw) >= 16:
            return raw.encode("utf-8")
    if settings.environment == "production":
        raise RuntimeError("SESSION_SECRET must be configured in production.")
    return b"theervu-local-dev-session-secret-change-in-env"


@dataclass(frozen=True)
class SessionClaims:
    """Authenticated principal claims."""

    subject_id: str
    email: str
    full_name: str
    role: str
    expires_at: int


def create_signed_token(
    *,
    subject_id: str,
    email: str,
    full_name: str,
    role: str,
    ttl_seconds: int = 60 * 60 * 24 * 7,
    settings: ApplicationSettings = application_settings,
) -> str:
    """Issue a signed HMAC-SHA256 bearer/cookie session token."""

    payload = {
        "sub": subject_id,
        "email": email,
        "name": full_name,
        "role": role,
        "exp": int(time.time()) + ttl_seconds,
        "jti": secrets.token_hex(8),
    }
    encoded = (
        base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
        .decode("ascii")
        .rstrip("=")
    )
    sig = (
        base64.urlsafe_b64encode(
            hmac.new(
                _get_signing_secret(settings), encoded.encode("ascii"), hashlib.sha256
            ).digest()
        )
        .decode("ascii")
        .rstrip("=")
    )
    return f"{encoded}.{sig}"


def verify_signed_token(
    token: str | None,
    settings: ApplicationSettings = application_settings,
) -> SessionClaims | None:
    """Validate signature and expiry of a session token."""

    if not token or "." not in token:
        return None
    encoded, signature = token.split(".", 1)
    if not encoded or not signature:
        return None
    try:
        expected_sig = (
            base64.urlsafe_b64encode(
                hmac.new(
                    _get_signing_secret(settings),
                    encoded.encode("ascii"),
                    hashlib.sha256,
                ).digest()
            )
            .decode("ascii")
            .rstrip("=")
        )
    except Exception:
        return None

    if not hmac.compare_digest(signature, expected_sig):
        return None

    padding = "=" * (-len(encoded) % 4)
    try:
        payload = json.loads(base64.urlsafe_b64decode(encoded + padding).decode("utf-8"))
        exp = int(payload["exp"])
        if exp <= int(time.time()):
            return None
        return SessionClaims(
            subject_id=str(payload["sub"]),
            email=str(payload["email"]),
            full_name=str(payload["name"]),
            role=str(payload["role"]),
            expires_at=exp,
        )
    except Exception:
        return None


def has_permission(role: str, permission: str) -> bool:
    """Check whether a role grants a specific server-side permission."""

    return permission in ROLE_PERMISSIONS.get(role, set())


def verify_env_admin_credentials(
    email: str,
    password: str,
    settings: ApplicationSettings = application_settings,
) -> tuple[bool, str]:
    """Check admin login against server-side environment secrets."""

    if settings.admin_email is None or settings.admin_password is None:
        return False, "not_configured"
    env_email = settings.admin_email.strip().lower()
    env_pass = settings.admin_password.get_secret_value()
    if not env_email or not env_pass:
        return False, "not_configured"

    email_ok = hmac.compare_digest(
        hashlib.sha256(email.strip().lower().encode("utf-8")).digest(),
        hashlib.sha256(env_email.encode("utf-8")).digest(),
    )
    pass_ok = hmac.compare_digest(
        hashlib.sha256(password.encode("utf-8")).digest(),
        hashlib.sha256(env_pass.encode("utf-8")).digest(),
    )
    if email_ok and pass_ok:
        return True, env_email
    return False, "invalid_credentials"


class SlidingWindowRateLimiter:
    """Thread-safe sliding-window rate limiter with stale-bucket pruning."""

    def __init__(
        self,
        max_requests: int = 30,
        window_seconds: int = 60,
        max_buckets: int = 2048,
    ) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.max_buckets = max_buckets
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _prune_stale_locked(self, cutoff: float) -> None:
        stale_keys = [
            key
            for key, bucket in self._buckets.items()
            if not bucket or bucket[-1] < cutoff
        ]
        for key in stale_keys:
            del self._buckets[key]

    def allow(self, key: str) -> bool:
        """Record an event and return True if within quota."""

        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            if len(self._buckets) >= self.max_buckets:
                self._prune_stale_locked(cutoff)
            bucket = self._buckets[key]
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= self.max_requests:
                return False
            bucket.append(now)
            return True
