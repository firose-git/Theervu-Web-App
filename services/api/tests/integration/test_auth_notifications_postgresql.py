"""Live PostgreSQL integration tests for auth_routes and notifications_routes."""

from __future__ import annotations

import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete

from theervu.api.application import application
from theervu.core.app_config import application_settings
from theervu.core.database_connection import (
    create_database_engine,
    create_database_session_factory,
)
from theervu.modules.identity.models import (
    IdentityAuthenticationSession,
    IdentityPasswordResetToken,
    IdentityUser,
    IdentityUserProfile,
)
from theervu.modules.operations.models import AuditLogEntry, UserNotification


@pytest.mark.asyncio
async def test_auth_and_notifications_postgresql_end_to_end() -> None:
    """Test auth lifecycle and user-scoped notifications against live PostgreSQL."""

    if application_settings.database_url is None:
        pytest.skip("DATABASE_URL is not configured.")

    engine = create_database_engine()
    assert engine is not None
    session_factory = create_database_session_factory(engine)

    suffix = uuid.uuid4().hex[:10]
    email_a = f"pgtest-a-{suffix}@theervu.local"
    email_b = f"pgtest-b-{suffix}@theervu.local"
    password = "PgTestUser#2026"
    new_password = "PgTestUserNew#2026"
    created_user_ids: list[uuid.UUID] = []

    try:
        async with application.router.lifespan_context(application):
            transport = ASGITransport(app=application)
            async with AsyncClient(transport=transport, base_url="http://localhost") as client:
                # 1. Register User A
                reg_a = await client.post(
                    "/api/v1/auth/register",
                    json={
                        "full_name": "PG Test User A",
                        "email": email_a,
                        "password": password,
                        "confirm_password": password,
                        "preferred_locale": "ta",
                    },
                )
                assert reg_a.status_code == 201, reg_a.text
                user_a_id = uuid.UUID(reg_a.json()["user"]["id"])
                created_user_ids.append(user_a_id)
                token_a = reg_a.json()["access_token"]

                # 2. Invalid login rejected
                bad_login = await client.post(
                    "/api/v1/auth/login",
                    json={"email": email_a, "password": "WrongPassword#1"},
                )
                assert bad_login.status_code == 401

                # 3. Valid login + /me
                login_a = await client.post(
                    "/api/v1/auth/login",
                    json={"email": email_a, "password": password},
                )
                assert login_a.status_code == 200
                assert login_a.json()["user"]["email"] == email_a

                me_a = await client.get(
                    "/api/v1/auth/me",
                    headers={"Authorization": f"Bearer {token_a}"},
                )
                assert me_a.status_code == 200
                assert me_a.json()["user"]["preferred_locale"] == "ta"

                # 4. Notifications list for User A (welcome notification created on register)
                notifs_a = await client.get(
                    "/api/v1/notifications",
                    headers={"Authorization": f"Bearer {token_a}"},
                )
                assert notifs_a.status_code == 200
                items_a = notifs_a.json()["notifications"]
                assert len(items_a) >= 1
                notif_a_id = items_a[0]["id"]
                assert items_a[0]["read"] is False

                # 5. Register User B and verify cross-user notification isolation
                reg_b = await client.post(
                    "/api/v1/auth/register",
                    json={
                        "full_name": "PG Test User B",
                        "email": email_b,
                        "password": password,
                        "confirm_password": password,
                        "preferred_locale": "en",
                    },
                )
                assert reg_b.status_code == 201
                user_b_id = uuid.UUID(reg_b.json()["user"]["id"])
                created_user_ids.append(user_b_id)
                token_b = reg_b.json()["access_token"]

                # User B cannot mark User A's notification as read
                cross_patch = await client.patch(
                    "/api/v1/notifications",
                    json={"id": notif_a_id},
                    headers={"Authorization": f"Bearer {token_b}"},
                )
                assert cross_patch.status_code == 200
                assert cross_patch.json()["marked"] == 0

                # User A marks own notification as read
                own_patch = await client.patch(
                    "/api/v1/notifications",
                    json={"id": notif_a_id},
                    headers={"Authorization": f"Bearer {token_a}"},
                )
                assert own_patch.status_code == 200
                assert own_patch.json()["marked"] == 1

                # 6. Change password + login with new password
                chg = await client.post(
                    "/api/v1/auth/change-password",
                    json={
                        "current_password": password,
                        "new_password": new_password,
                        "confirm_password": new_password,
                    },
                    headers={"Authorization": f"Bearer {token_a}"},
                )
                assert chg.status_code == 200

                login_new = await client.post(
                    "/api/v1/auth/login",
                    json={"email": email_a, "password": new_password},
                )
                assert login_new.status_code == 200

                # 7. Unauthenticated /notifications rejected (fresh client without cookies)
                async with AsyncClient(transport=transport, base_url="http://localhost") as anon:
                    unauth_notif = await anon.get("/api/v1/notifications")
                    assert unauth_notif.status_code == 401

                # 8. Logout
                logout_res = await client.post(
                    "/api/v1/auth/logout",
                    headers={"Authorization": f"Bearer {token_a}"},
                )
                assert logout_res.status_code == 200
    finally:
        # Clean up only test-created records
        if created_user_ids:
            async with session_factory() as cleanup:
                await cleanup.execute(
                    delete(UserNotification).where(UserNotification.user_id.in_(created_user_ids))
                )
                await cleanup.execute(
                    delete(IdentityPasswordResetToken).where(
                        IdentityPasswordResetToken.user_id.in_(created_user_ids)
                    )
                )
                await cleanup.execute(
                    delete(IdentityAuthenticationSession).where(
                        IdentityAuthenticationSession.user_id.in_(created_user_ids)
                    )
                )
                await cleanup.execute(
                    delete(IdentityUserProfile).where(
                        IdentityUserProfile.user_id.in_(created_user_ids)
                    )
                )
                await cleanup.execute(
                    delete(IdentityUser).where(IdentityUser.user_id.in_(created_user_ids))
                )
                await cleanup.execute(
                    delete(AuditLogEntry).where(
                        AuditLogEntry.actor_identifier.in_([email_a, email_b])
                    )
                )
                await cleanup.commit()
        await engine.dispose()
