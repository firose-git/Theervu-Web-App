"""Tests for reusable THEERVU database model mixins."""

import uuid

from sqlalchemy import DateTime, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from theervu.core.database_model_base import DatabaseModelBase
from theervu.core.database_model_mixins import (
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)


class ExampleDatabaseModel(
    UUIDPrimaryKeyMixin,
    TimestampMixin,
    DatabaseModelBase,
):
    """Temporary model used to inspect shared model conventions."""

    __tablename__ = "test_database_model_mixins"

    name: Mapped[str] = mapped_column(nullable=False)


def test_uuid_primary_key_is_configured() -> None:
    """Verify UUID type, primary-key constraint and UUID generator."""

    identifier_column = ExampleDatabaseModel.__table__.c.id

    assert isinstance(identifier_column.type, Uuid)
    assert identifier_column.primary_key is True
    assert identifier_column.default is not None
    assert identifier_column.default.is_callable
    assert identifier_column.default.arg.__wrapped__ is uuid.uuid4


def test_timestamps_are_timezone_aware() -> None:
    """Verify timestamp columns use timezone-aware DateTime types."""

    created_at = ExampleDatabaseModel.__table__.c.created_at
    updated_at = ExampleDatabaseModel.__table__.c.updated_at

    assert isinstance(created_at.type, DateTime)
    assert created_at.type.timezone is True
    assert created_at.nullable is False
    assert created_at.server_default is not None

    assert isinstance(updated_at.type, DateTime)
    assert updated_at.type.timezone is True
    assert updated_at.nullable is False
    assert updated_at.server_default is not None
    assert updated_at.onupdate is not None


def test_model_inherits_shared_metadata() -> None:
    """Verify models inherit the project's shared declarative metadata."""

    assert ExampleDatabaseModel.metadata is DatabaseModelBase.metadata
    assert "test_database_model_mixins" in DatabaseModelBase.metadata.tables
