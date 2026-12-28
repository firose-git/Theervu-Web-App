"""Tests for THEERVU evidence and extracted-fact database models."""

import uuid

from sqlalchemy import CheckConstraint, ForeignKey

from theervu.core.database_model_base import DatabaseModelBase
from theervu.core.database_model_registry import (
    EvidenceFile,
    ExtractedFact,
)


def test_evidence_and_fact_tables_have_unique_names() -> None:
    table_names = [table.name for table in DatabaseModelBase.metadata.sorted_tables]

    assert len(table_names) == len(set(table_names))
    assert EvidenceFile.__tablename__ == "evidence_files"
    assert ExtractedFact.__tablename__ == "extracted_facts"


def test_evidence_file_has_entity_specific_primary_key() -> None:
    primary_key_columns = [column.name for column in EvidenceFile.__table__.primary_key.columns]

    assert primary_key_columns == ["evidence_file_id"]


def test_extracted_fact_has_entity_specific_primary_key() -> None:
    primary_key_columns = [column.name for column in ExtractedFact.__table__.primary_key.columns]

    assert primary_key_columns == ["extracted_fact_id"]


def test_evidence_file_references_case_record() -> None:
    foreign_keys = EvidenceFile.__table__.c.case_id.foreign_keys

    assert len(foreign_keys) == 1
    foreign_key = next(iter(foreign_keys))
    assert isinstance(foreign_key, ForeignKey)
    assert foreign_key.target_fullname == "case_records.case_id"


def test_extracted_fact_references_case_and_evidence() -> None:
    case_foreign_keys = ExtractedFact.__table__.c.case_id.foreign_keys
    evidence_foreign_keys = ExtractedFact.__table__.c.evidence_file_id.foreign_keys

    assert next(iter(case_foreign_keys)).target_fullname == ("case_records.case_id")
    assert next(iter(evidence_foreign_keys)).target_fullname == ("evidence_files.evidence_file_id")
    assert ExtractedFact.__table__.c.evidence_file_id.nullable is True


def test_candidate_and_confirmed_values_are_separate_columns() -> None:
    columns = ExtractedFact.__table__.columns

    assert "candidate_value" in columns
    assert "confirmed_value" in columns
    assert columns["candidate_value"].nullable is False
    assert columns["confirmed_value"].nullable is True


def test_evidence_object_key_is_unique() -> None:
    object_key_column = EvidenceFile.__table__.c.object_key

    assert object_key_column.unique is True
    assert object_key_column.nullable is False


def test_evidence_file_size_constraint_exists() -> None:
    constraints = [
        constraint
        for constraint in EvidenceFile.__table__.constraints
        if isinstance(constraint, CheckConstraint)
    ]

    assert any("file_size_bytes >= 0" in str(constraint.sqltext) for constraint in constraints)


def test_extracted_fact_page_number_constraint_exists() -> None:
    constraints = [
        constraint
        for constraint in ExtractedFact.__table__.constraints
        if isinstance(constraint, CheckConstraint)
    ]

    assert any("source_page_number" in str(constraint.sqltext) for constraint in constraints)


def test_models_use_uuid_primary_key_defaults() -> None:
    evidence_default = EvidenceFile.__table__.c.evidence_file_id.default
    fact_default = ExtractedFact.__table__.c.extracted_fact_id.default

    assert evidence_default is not None
    assert fact_default is not None
    assert evidence_default.is_callable
    assert evidence_default.arg.__wrapped__ is uuid.uuid4
    assert fact_default.is_callable
    assert fact_default.arg.__wrapped__ is uuid.uuid4
