"""Authentication, registration, password recovery, guest session, and profile routes."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select, update

from theervu.api.dependencies.auth_dependencies import (
    _extract_token,
    auth_rate_limiter,
    get_current_user_claims,
    get_repository,
)
from theervu.core.app_config import application_settings
from theervu.core.local_repository import LocalRelationalRepository, utc_future_iso, utc_now_iso
from theervu.core.security import (
    SessionClaims,
    create_signed_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    validate_email,
    validate_password_strength,
    verify_password,
)
from theervu.modules.cases.models import CaseRecord
from theervu.modules.identity.auth_repository import (
    consume_pg_password_reset_token,
    count_user_cases,
    create_pg_auth_session,
    create_pg_guest_session,
    create_pg_password_reset_token,
    get_user_by_email,
    get_user_by_id,
    record_pg_audit,
    register_pg_user,
    revoke_pg_auth_session,
    sanitize_pg_user,
)
from theervu.modules.identity.models import (
    IdentityGuestSession,
    IdentityPasswordResetToken,
)
from theervu.modules.operations.notifications_repository import create_user_notification

auth_router = APIRouter(prefix="/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: str
    password: str
    confirm_password: str
    preferred_locale: str = Field(default="en", pattern="^(en|ta)$")


class LoginRequest(BaseModel):
    email: str
    password: str = Field(min_length=1)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: str
    confirm_password: str


class ForgotPasswordRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=16)
    new_password: str
    confirm_password: str


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=100)
    preferred_locale: str | None = Field(default=None, pattern="^(en|ta)$")
    notification_preferences: dict[str, bool] | None = None


class GuestConvertRequest(BaseModel):
    guest_token: str = Field(min_length=16)


def _set_user_cookie(response: Response, token: str, request: Request) -> None:
    is_secure = (
        application_settings.environment == "production" or request.url.scheme == "https"
    )
    response.set_cookie(
        key="theervu_user_session",
        value=token,
        httponly=True,
        samesite="lax",
        secure=is_secure,
        max_age=60 * 60 * 24 * 7,
        path="/",
    )


def _sanitize_user(row: dict[str, Any], case_count: int = 0) -> dict[str, Any]:
    prefs = {}
    try:
        prefs = json.loads(row.get("notification_preferences") or "{}")
    except Exception:
        prefs = {}
    return {
        "id": row["user_id"],
        "full_name": row["full_name"],
        "email": row["email"],
        "preferred_locale": row["preferred_locale"],
        "role": row["role_code"],
        "case_count": case_count,
        "notification_preferences": prefs,
        "deletion_requested_at": row.get("deletion_requested_at"),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


@auth_router.post("/register", status_code=201)
async def register_user(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Create a new user account with scrypt password hashing and signed session."""

    client_key = request.client.host if request.client else "unknown"
    if not auth_rate_limiter.allow(f"reg:{client_key}"):
        raise HTTPException(status_code=429)

    try:
        email = validate_email(payload.email)
        validate_password_strength(payload.password)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={"code": "VALIDATION_ERROR", "message": str(exc)},
        ) from exc

    if payload.password != payload.confirm_password:
        raise HTTPException(
            status_code=400,
            detail={"code": "PASSWORD_MISMATCH", "message": "Passwords do not match."},
        )

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            if await get_user_by_email(db_session, email) is not None:
                raise HTTPException(
                    status_code=409,
                    detail={
                        "code": "EMAIL_EXISTS",
                        "message": "An account with this email address already exists.",
                    },
                )
            full_name = payload.full_name.strip()
            user, profile = await register_pg_user(
                db_session,
                email=email,
                full_name=full_name,
                password_hash=hash_password(payload.password),
                preferred_locale=payload.preferred_locale,
            )
            token = create_signed_token(
                subject_id=str(user.user_id),
                email=email,
                full_name=full_name,
                role="user",
            )
            await create_pg_auth_session(
                db_session,
                user_id=user.user_id,
                token_hash=hash_token(token),
                role_code="user",
            )
            _set_user_cookie(response, token, request)
            return {"user": sanitize_pg_user(user, profile, 0), "access_token": token}

    existing = repo.execute_one("SELECT user_id FROM users WHERE email = ?", (email,))
    if existing:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "EMAIL_EXISTS",
                "message": "An account with this email address already exists.",
            },
        )

    user_id = str(uuid.uuid4())
    now = utc_now_iso()
    full_name = payload.full_name.strip()
    repo.execute_write(
        """
        INSERT INTO users (
            user_id, email, full_name, password_hash, preferred_locale, role_code,
            is_active, notification_preferences, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, 'user', 1, ?, ?, ?)
        """,
        (
            user_id,
            email,
            full_name,
            hash_password(payload.password),
            payload.preferred_locale,
            json.dumps({"case_updates": True, "security_alerts": True}),
            now,
            now,
        ),
    )
    repo.record_audit(
        actor_type="user",
        actor_email=email,
        action="USER_REGISTERED",
        detail=f"Registered account {user_id}",
    )
    repo.create_notification(
        user_id=user_id,
        kind="security",
        title="Welcome to THEERVU",
        message="Your private workspace is ready.",
        href="/app/problem/start",
    )

    token = create_signed_token(
        subject_id=user_id,
        email=email,
        full_name=full_name,
        role="user",
    )
    _set_user_cookie(response, token, request)
    row = repo.execute_one("SELECT * FROM users WHERE user_id = ?", (user_id,))
    assert row is not None
    return {"user": _sanitize_user(row, 0), "access_token": token}


@auth_router.post("/login")
async def login_user(
    payload: LoginRequest,
    request: Request,
    response: Response,
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Authenticate an existing registered user."""

    client_key = request.client.host if request.client else "unknown"
    if not auth_rate_limiter.allow(f"login:{client_key}"):
        raise HTTPException(status_code=429)

    try:
        email = validate_email(payload.email)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_EMAIL", "message": str(exc)},
        ) from exc

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            found = await get_user_by_email(db_session, email)
            if not found or not found[1].is_active or not verify_password(
                payload.password, found[1].password_hash
            ):
                await record_pg_audit(
                    db_session,
                    actor_type="system",
                    actor_identifier=email,
                    action_code="USER_LOGIN_FAILED",
                    detail_summary="Invalid email or password attempt",
                )
                await db_session.commit()
                raise HTTPException(
                    status_code=401,
                    detail={
                        "code": "INVALID_CREDENTIALS",
                        "message": "Incorrect email address or password.",
                    },
                )
            user, profile = found
            case_count = await count_user_cases(db_session, user.user_id)
            await record_pg_audit(
                db_session,
                actor_type="user",
                actor_identifier=email,
                action_code="USER_LOGIN",
                detail_summary="Signed in to user workspace",
            )
            token = create_signed_token(
                subject_id=str(user.user_id),
                email=profile.email,
                full_name=profile.full_name,
                role="user",
            )
            await create_pg_auth_session(
                db_session,
                user_id=user.user_id,
                token_hash=hash_token(token),
                role_code="user",
            )
            _set_user_cookie(response, token, request)
            return {"user": sanitize_pg_user(user, profile, case_count), "access_token": token}

    row = repo.execute_one("SELECT * FROM users WHERE email = ? AND is_active = 1", (email,))
    if not row or not verify_password(payload.password, row["password_hash"]):
        repo.record_audit(
            actor_type="system",
            actor_email=email,
            action="USER_LOGIN_FAILED",
            detail="Invalid email or password attempt",
        )
        raise HTTPException(
            status_code=401,
            detail={
                "code": "INVALID_CREDENTIALS",
                "message": "Incorrect email address or password.",
            },
        )

    case_count_row = repo.execute_one(
        "SELECT COUNT(*) AS cnt FROM cases WHERE owner_user_id = ?", (row["user_id"],)
    )
    case_count = int(case_count_row["cnt"]) if case_count_row else 0
    repo.record_audit(
        actor_type="user",
        actor_email=email,
        action="USER_LOGIN",
        detail="Signed in to user workspace",
    )

    token = create_signed_token(
        subject_id=row["user_id"],
        email=row["email"],
        full_name=row["full_name"],
        role="user",
    )
    _set_user_cookie(response, token, request)
    return {"user": _sanitize_user(row, case_count), "access_token": token}


@auth_router.post("/logout")
async def logout_user(
    request: Request,
    response: Response,
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, bool]:
    """Revoke active PostgreSQL session (when configured) and clear user session cookie."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    raw_token = _extract_token(request, "theervu_user_session")
    try:
        claims = await get_current_user_claims(request)
        if session_factory is not None:
            async with session_factory() as db_session:
                if raw_token:
                    await revoke_pg_auth_session(db_session, token_hash=hash_token(raw_token))
                await record_pg_audit(
                    db_session,
                    actor_type="user",
                    actor_identifier=claims.email,
                    action_code="USER_LOGOUT",
                    detail_summary="Signed out of workspace and revoked session",
                )
                await db_session.commit()
        else:
            repo.record_audit(
                actor_type="user",
                actor_email=claims.email,
                action="USER_LOGOUT",
                detail="Signed out of workspace",
            )
    except HTTPException:
        pass
    response.delete_cookie("theervu_user_session", path="/")
    return {"ok": True}


@auth_router.get("/me")
async def get_me(
    request: Request,
    claims: SessionClaims = Depends(get_current_user_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Return the authenticated user's profile."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        try:
            user_uuid = uuid.UUID(claims.subject_id)
        except ValueError as exc:
            raise HTTPException(status_code=401) from exc
        async with session_factory() as db_session:
            found = await get_user_by_id(db_session, user_uuid)
            if not found or not found[1].is_active:
                raise HTTPException(status_code=401)
            case_count = await count_user_cases(db_session, user_uuid)
            return {"user": sanitize_pg_user(found[0], found[1], case_count)}

    row = repo.execute_one("SELECT * FROM users WHERE user_id = ?", (claims.subject_id,))
    if not row:
        raise HTTPException(status_code=401)
    cnt_row = repo.execute_one(
        "SELECT COUNT(*) AS cnt FROM cases WHERE owner_user_id = ?", (claims.subject_id,)
    )
    return {"user": _sanitize_user(row, int(cnt_row["cnt"]) if cnt_row else 0)}


@auth_router.patch("/profile")
async def update_profile(
    payload: ProfileUpdateRequest,
    request: Request,
    claims: SessionClaims = Depends(get_current_user_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Update display name, preferred language, or notification settings."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        try:
            user_uuid = uuid.UUID(claims.subject_id)
        except ValueError as exc:
            raise HTTPException(status_code=404) from exc
        async with session_factory() as db_session:
            found = await get_user_by_id(db_session, user_uuid)
            if not found:
                raise HTTPException(status_code=404)
            user, profile = found
            if payload.full_name:
                profile.full_name = payload.full_name.strip()
            if payload.preferred_locale:
                user.preferred_locale = payload.preferred_locale
            if payload.notification_preferences is not None:
                profile.notification_preferences = dict(payload.notification_preferences)
            await db_session.commit()
            await db_session.refresh(user)
            await db_session.refresh(profile)
            return {"user": sanitize_pg_user(user, profile)}

    row = repo.execute_one("SELECT * FROM users WHERE user_id = ?", (claims.subject_id,))
    if not row:
        raise HTTPException(status_code=404)

    new_name = payload.full_name.strip() if payload.full_name else row["full_name"]
    new_locale = payload.preferred_locale or row["preferred_locale"]
    new_prefs = (
        json.dumps(payload.notification_preferences)
        if payload.notification_preferences is not None
        else row["notification_preferences"]
    )
    now = utc_now_iso()
    repo.execute_write(
        """
        UPDATE users
        SET full_name = ?, preferred_locale = ?, notification_preferences = ?, updated_at = ?
        WHERE user_id = ?
        """,
        (new_name, new_locale, new_prefs, now, claims.subject_id),
    )
    updated = repo.execute_one("SELECT * FROM users WHERE user_id = ?", (claims.subject_id,))
    assert updated is not None
    return {"user": _sanitize_user(updated)}


@auth_router.post("/change-password")
async def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    claims: SessionClaims = Depends(get_current_user_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Change the password for the authenticated user."""

    if payload.new_password != payload.confirm_password:
        raise HTTPException(
            status_code=400,
            detail={"code": "PASSWORD_MISMATCH", "message": "New passwords do not match."},
        )
    if payload.new_password == payload.current_password:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "PASSWORD_UNCHANGED",
                "message": "New password must differ from current password.",
            },
        )
    try:
        validate_password_strength(payload.new_password)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={"code": "WEAK_PASSWORD", "message": str(exc)},
        ) from exc

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        user_uuid = uuid.UUID(claims.subject_id)
        async with session_factory() as db_session:
            found = await get_user_by_id(db_session, user_uuid)
            if not found or not verify_password(payload.current_password, found[1].password_hash):
                raise HTTPException(
                    status_code=401,
                    detail={
                        "code": "INVALID_PASSWORD",
                        "message": "Current password is incorrect.",
                    },
                )
            found[1].password_hash = hash_password(payload.new_password)
            await record_pg_audit(
                db_session,
                actor_type="user",
                actor_identifier=claims.email,
                action_code="PASSWORD_CHANGED",
                detail_summary="Updated account password",
            )
            await create_user_notification(
                db_session,
                user_id=user_uuid,
                kind="security",
                title="Password updated",
                message="Your account password was changed successfully.",
                href="/app/account",
            )
            await db_session.commit()
        return {"ok": True, "message": "Your password has been updated."}

    row = repo.execute_one("SELECT * FROM users WHERE user_id = ?", (claims.subject_id,))
    if not row or not verify_password(payload.current_password, row["password_hash"]):
        raise HTTPException(
            status_code=401,
            detail={"code": "INVALID_PASSWORD", "message": "Current password is incorrect."},
        )

    now = utc_now_iso()
    repo.execute_write(
        "UPDATE users SET password_hash = ?, updated_at = ? WHERE user_id = ?",
        (hash_password(payload.new_password), now, claims.subject_id),
    )
    repo.record_audit(
        actor_type="user",
        actor_email=claims.email,
        action="PASSWORD_CHANGED",
        detail="Updated account password",
    )
    repo.create_notification(
        user_id=claims.subject_id,
        kind="security",
        title="Password updated",
        message="Your account password was changed successfully.",
        href="/app/account",
    )
    return {"ok": True, "message": "Your password has been updated."}


@auth_router.post("/forgot-password")
async def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Issue a one-time 15-minute password recovery token."""

    try:
        email = validate_email(payload.email)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_EMAIL", "message": str(exc)},
        ) from exc

    session_factory = getattr(request.app.state, "database_session_factory", None)
    raw_token: str | None = None
    if session_factory is not None:
        async with session_factory() as db_session:
            found = await get_user_by_email(db_session, email)
            if found:
                user_uuid = found[0].user_id
                await db_session.execute(
                    update(IdentityPasswordResetToken)
                    .where(
                        IdentityPasswordResetToken.user_id == user_uuid,
                        IdentityPasswordResetToken.used_at.is_(None),
                    )
                    .values(used_at=datetime.now(UTC))
                )
                raw_token, token_hash_val = generate_opaque_token()
                await create_pg_password_reset_token(
                    db_session,
                    user_id=user_uuid,
                    token_hash=token_hash_val,
                    ttl_minutes=15,
                )
                await record_pg_audit(
                    db_session,
                    actor_type="system",
                    actor_identifier=email,
                    action_code="PASSWORD_RESET_REQUESTED",
                    detail_summary="Issued 15-minute reset token",
                )
                await db_session.commit()
    else:
        user = repo.execute_one("SELECT user_id, email FROM users WHERE email = ?", (email,))
        if user:
            now = utc_now_iso()
            repo.execute_write(
                "UPDATE password_reset_tokens SET used_at = ? "
                "WHERE user_id = ? AND used_at IS NULL",
                (now, user["user_id"]),
            )
            raw_token, token_hash_val = generate_opaque_token()
            repo.execute_write(
                """
                INSERT INTO password_reset_tokens (
                    token_hash, user_id, email, expires_at, used_at, created_at
                )
                VALUES (?, ?, ?, ?, NULL, ?)
                """,
                (token_hash_val, user["user_id"], email, utc_future_iso(minutes=15), now),
            )
            repo.record_audit(
                actor_type="system",
                actor_email=email,
                action="PASSWORD_RESET_REQUESTED",
                detail="Issued 15-minute reset token",
            )

    is_dev = application_settings.environment != "production"
    res: dict[str, Any] = {
        "ok": True,
        "message": (
            "If an account exists for that email address, a password reset code has been prepared."
        ),
    }
    local_hosts = {"localhost", "127.0.0.1", "test", "testserver"}
    if is_dev and raw_token and request.url.hostname in local_hosts:
        res["dev_mode"] = True
        res["dev_reset_token"] = raw_token
    return res


@auth_router.post("/reset-password")
async def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    response: Response,
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Verify reset token and update password."""

    if payload.new_password != payload.confirm_password:
        raise HTTPException(
            status_code=400,
            detail={"code": "PASSWORD_MISMATCH", "message": "Passwords do not match."},
        )
    try:
        validate_password_strength(payload.new_password)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={"code": "WEAK_PASSWORD", "message": str(exc)},
        ) from exc

    t_hash = hash_token(payload.token.strip())
    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            updated_profile = await consume_pg_password_reset_token(
                db_session,
                token_hash=t_hash,
                new_password_hash=hash_password(payload.new_password),
            )
            if updated_profile is None:
                raise HTTPException(
                    status_code=400,
                    detail={
                        "code": "INVALID_RESET_TOKEN",
                        "message": "Reset code is invalid, expired, or already used.",
                    },
                )
            await record_pg_audit(
                db_session,
                actor_type="user",
                actor_identifier=updated_profile.email,
                action_code="PASSWORD_RESET_COMPLETED",
                detail_summary="Completed password reset via one-time token",
            )
            await db_session.commit()
        response.delete_cookie("theervu_user_session", path="/")
        return {"ok": True, "message": "Password reset successful. Please sign in."}

    record = repo.execute_one("SELECT * FROM password_reset_tokens WHERE token_hash = ?", (t_hash,))
    if not record or record["used_at"] is not None:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "INVALID_RESET_TOKEN",
                "message": "Reset code is invalid or already used.",
            },
        )
    if record["expires_at"] <= utc_now_iso():
        raise HTTPException(
            status_code=400,
            detail={"code": "EXPIRED_RESET_TOKEN", "message": "Reset code has expired."},
        )

    now = utc_now_iso()
    repo.execute_write(
        "UPDATE users SET password_hash = ?, updated_at = ? WHERE user_id = ?",
        (hash_password(payload.new_password), now, record["user_id"]),
    )
    repo.execute_write(
        "UPDATE password_reset_tokens SET used_at = ? WHERE token_hash = ?",
        (now, t_hash),
    )
    repo.record_audit(
        actor_type="user",
        actor_email=record["email"],
        action="PASSWORD_RESET_COMPLETED",
        detail="Completed password reset via one-time token",
    )
    response.delete_cookie("theervu_user_session", path="/")
    return {"ok": True, "message": "Password reset successful. Please sign in."}


@auth_router.post("/guest-sessions", status_code=201)
async def create_guest_session(
    request: Request,
    response: Response,
    locale: str = "en",
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Create a short-lived opaque guest session for friction-free exploration."""

    raw_secret, secret_hash = generate_opaque_token()
    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            guest = await create_pg_guest_session(
                db_session,
                token_hash=secret_hash,
                ttl_days=2,
            )
            guest_id = str(guest.guest_session_id)
    else:
        guest_id = str(uuid.uuid4())
        now = utc_now_iso()
        expires = utc_future_iso(days=2)
        repo.execute_write(
            """
            INSERT INTO guest_sessions (
                guest_session_id, token_hash, preferred_locale, expires_at, created_at
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (guest_id, secret_hash, locale if locale in {"en", "ta"} else "en", expires, now),
        )
    token = create_signed_token(
        subject_id=guest_id,
        email="guest@theervu.local",
        full_name="Guest",
        role="guest",
        ttl_seconds=60 * 60 * 48,
    )
    _set_user_cookie(response, token, request)
    return {"guest_session_id": guest_id, "guest_token": raw_secret, "access_token": token}


@auth_router.post("/guest-sessions/convert")
async def convert_guest_cases(
    payload: GuestConvertRequest,
    request: Request,
    claims: SessionClaims = Depends(get_current_user_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Transfer guest-owned cases into the authenticated user account transactionally."""

    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            guest = (
                await db_session.execute(
                    select(IdentityGuestSession).where(
                        IdentityGuestSession.token_hash == hash_token(payload.guest_token)
                    )
                )
            ).scalar_one_or_none()
            if not guest:
                raise HTTPException(
                    status_code=404,
                    detail={
                        "code": "GUEST_SESSION_NOT_FOUND",
                        "message": "Guest session not found.",
                    },
                )
            result = await db_session.execute(
                update(CaseRecord)
                .where(CaseRecord.guest_session_id == guest.guest_session_id)
                .values(owner_user_id=uuid.UUID(claims.subject_id), guest_session_id=None)
            )
            moved = int(getattr(result, "rowcount", 0) or 0)
            await record_pg_audit(
                db_session,
                actor_type="user",
                actor_identifier=claims.email,
                action_code="GUEST_CASES_CONVERTED",
                detail_summary=f"Transferred {moved} guest case(s)",
            )
            await db_session.commit()
        return {"ok": True, "transferred_cases": moved}

    guest = repo.execute_one(
        "SELECT guest_session_id FROM guest_sessions WHERE token_hash = ?",
        (hash_token(payload.guest_token),),
    )
    if not guest:
        raise HTTPException(
            status_code=404,
            detail={"code": "GUEST_SESSION_NOT_FOUND", "message": "Guest session not found."},
        )
    moved = repo.execute_write(
        """
        UPDATE cases
        SET owner_user_id = ?, guest_session_id = NULL, user_email = ?, updated_at = ?
        WHERE guest_session_id = ?
        """,
        (claims.subject_id, claims.email, utc_now_iso(), guest["guest_session_id"]),
    )
    repo.record_audit(
        actor_type="user",
        actor_email=claims.email,
        action="GUEST_CASES_CONVERTED",
        detail=f"Transferred {moved} guest case(s)",
    )
    return {"ok": True, "transferred_cases": moved}


@auth_router.post("/deletion-request")
async def request_account_deletion(
    request: Request,
    claims: SessionClaims = Depends(get_current_user_claims),  # noqa: B008
    repo: LocalRelationalRepository = Depends(get_repository),  # noqa: B008
) -> dict[str, Any]:
    """Record an explicit user account-deletion request for policy compliance."""

    now = utc_now_iso()
    session_factory = getattr(request.app.state, "database_session_factory", None)
    if session_factory is not None:
        async with session_factory() as db_session:
            await record_pg_audit(
                db_session,
                actor_type="user",
                actor_identifier=claims.email,
                action_code="ACCOUNT_DELETION_REQUESTED",
                detail_summary=f"User {claims.subject_id} requested deletion",
            )
            await db_session.commit()
        return {"ok": True, "requested_at": now}

    repo.execute_write(
        "UPDATE users SET deletion_requested_at = ?, updated_at = ? WHERE user_id = ?",
        (now, now, claims.subject_id),
    )
    repo.record_audit(
        actor_type="user",
        actor_email=claims.email,
        action="ACCOUNT_DELETION_REQUESTED",
        detail=f"User {claims.subject_id} requested deletion",
    )
    return {"ok": True, "requested_at": now}
