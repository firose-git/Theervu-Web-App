"""Tests for THEERVU identity and case database models."""

import uuid

from sqlalchemy import CheckConstraint, Uuid

from theervu.core.database_model_base import DatabaseModelBase
from theervu.core.database_model_registry import REGISTERED_DATABASE_MODELS
from theervu.modules.cases.models import CaseEvent, CaseParty, CaseRecord
from theervu.modules.identity.models import IdentityGuestSession, IdentityUser


def test_registered_models_have_distinct_table_names() -> None:
    """Verify every registered model has a unique explicit table name."""

    table_names = [model.__tablename__ for model in REGISTERED_DATABASE_MODELS]

    assert len(table_names) == len(set(table_names))
    expected_tables = {
        "identity_users",
        "identity_guest_sessions",
        "case_records",
        "case_parties",
        "case_events",
        "evidence_files",
        "extracted_facts",
        "classification_issue_categories",
        "knowledge_authority_directory",
        "knowledge_sources",
        "knowledge_rules",
        "knowledge_rule_sources",
    }
    assert expected_tables.issubset(set(table_names))


def test_primary_keys_have_entity_specific_names() -> None:
    """Verify each table uses a descriptive primary-key column."""

    expected_primary_keys = {
        "identity_users": "user_id",
        "identity_guest_sessions": "guest_session_id",
        "case_records": "case_id",
        "case_parties": "case_party_id",
        "case_events": "case_event_id",
    }

    for table_name, column_name in expected_primary_keys.items():
        table = DatabaseModelBase.metadata.tables[table_name]

        assert list(table.primary_key.columns.keys()) == [column_name]
        assert isinstance(table.c[column_name].type, Uuid)


def test_identity_unique_constraints_exist() -> None:
    """Verify external identity and guest token hashes are unique."""

    assert IdentityUser.__table__.c.auth_subject.unique is True
    assert IdentityGuestSession.__table__.c.token_hash.unique is True


def test_case_record_has_exactly_one_owner_constraint() -> None:
    """Verify cases cannot have both or neither ownership paths."""

    constraints = [
        constraint
        for constraint in CaseRecord.__table__.constraints
        if isinstance(constraint, CheckConstraint)
    ]

    assert len(constraints) == 1
    assert "owner_user_id" in str(constraints[0].sqltext)
    assert "guest_session_id" in str(constraints[0].sqltext)


def test_case_relationship_columns_reference_expected_tables() -> None:
    """Verify case party and event foreign keys reference case records."""

    assert (
        next(iter(CaseParty.__table__.c.case_id.foreign_keys)).target_fullname
        == "case_records.case_id"
    )

    assert (
        next(iter(CaseEvent.__table__.c.case_id.foreign_keys)).target_fullname
        == "case_records.case_id"
    )


def test_case_record_owner_columns_reference_identity_tables() -> None:
    """Verify both ownership paths reference their correct identity tables."""

    assert (
        next(iter(CaseRecord.__table__.c.owner_user_id.foreign_keys)).target_fullname
        == "identity_users.user_id"
    )

    assert (
        next(iter(CaseRecord.__table__.c.guest_session_id.foreign_keys)).target_fullname
        == "identity_guest_sessions.guest_session_id"
    )


def test_uuid_defaults_generate_unique_identifiers() -> None:
    """Verify UUID primary-key defaults produce UUID values."""

    for model in REGISTERED_DATABASE_MODELS:
        primary_key_column = next(iter(model.__table__.primary_key.columns))
        generated_identifier = primary_key_column.default.arg(None)

        assert isinstance(generated_identifier, uuid.UUID)


def test_models_share_the_project_metadata() -> None:
    """Verify all domain models use the common declarative metadata."""

    for model in REGISTERED_DATABASE_MODELS:
        assert model.metadata is DatabaseModelBase.metadata
