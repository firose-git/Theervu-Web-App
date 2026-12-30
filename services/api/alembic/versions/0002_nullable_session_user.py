"""Allow nullable user_id on identity_authentication_sessions for env-super-admin revocation.

Revision ID: 0002_nullable_session_user
Revises: 0001_initial_schema
Create Date: 2026-12-31 00:00:00+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_nullable_session_user"
down_revision: str | Sequence[str] | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Allow env-super-admin sessions without an identity_users FK row."""

    op.alter_column(
        "identity_authentication_sessions",
        "user_id",
        existing_type=sa.Uuid(),
        nullable=True,
    )


def downgrade() -> None:
    """Restore NOT NULL constraint after removing env-super-admin session rows."""

    op.execute(sa.text("DELETE FROM identity_authentication_sessions WHERE user_id IS NULL"))
    op.alter_column(
        "identity_authentication_sessions",
        "user_id",
        existing_type=sa.Uuid(),
        nullable=False,
    )
