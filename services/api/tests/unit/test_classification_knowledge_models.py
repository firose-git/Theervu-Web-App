"""Tests for THEERVU classification and knowledge models."""

from theervu.core.database_model_base import DatabaseModelBase
from theervu.core.database_model_registry import (
    AuthorityDirectoryEntry,
    IssueCategory,
    KnowledgeRule,
    KnowledgeRuleSource,
    KnowledgeSource,
)


def test_new_tables_have_unique_names() -> None:
    names = [table.name for table in DatabaseModelBase.metadata.sorted_tables]
    assert len(names) == len(set(names))


def test_models_use_entity_specific_primary_keys() -> None:
    expected = {
        IssueCategory: "issue_category_id",
        AuthorityDirectoryEntry: "authority_directory_entry_id",
        KnowledgeSource: "knowledge_source_id",
        KnowledgeRule: "knowledge_rule_id",
        KnowledgeRuleSource: "knowledge_rule_source_id",
    }
    for model, primary_key_name in expected.items():
        assert list(model.__table__.primary_key.columns.keys()) == [primary_key_name]


def test_issue_category_supports_hierarchy() -> None:
    parent_column = IssueCategory.__table__.c.parent_category_id
    assert parent_column.nullable is True
    assert next(iter(parent_column.foreign_keys)).target_fullname == (
        "classification_issue_categories.issue_category_id"
    )


def test_issue_category_code_is_unique_per_jurisdiction() -> None:
    constraints = IssueCategory.__table__.constraints
    assert any(
        getattr(constraint, "name", None) == "uq_classification_issue_categories_jurisdiction_code"
        for constraint in constraints
    )


def test_authority_has_jurisdiction_and_official_url_field() -> None:
    columns = AuthorityDirectoryEntry.__table__.columns
    assert columns["jurisdiction_code"].nullable is False
    assert "official_url" in columns


def test_knowledge_source_tracks_review_provenance() -> None:
    columns = KnowledgeSource.__table__.columns
    for name in (
        "owner_reference",
        "reviewer_reference",
        "effective_date",
        "last_checked_at",
        "review_by_date",
        "version_label",
        "status",
    ):
        assert name in columns


def test_rule_is_versioned_and_category_scoped() -> None:
    columns = KnowledgeRule.__table__.columns
    assert columns["version_number"].nullable is False
    assert next(iter(columns["issue_category_id"].foreign_keys)).target_fullname == (
        "classification_issue_categories.issue_category_id"
    )


def test_rule_source_links_rule_and_source() -> None:
    columns = KnowledgeRuleSource.__table__.columns
    assert next(iter(columns["knowledge_rule_id"].foreign_keys)).target_fullname == (
        "knowledge_rules.knowledge_rule_id"
    )
    assert next(iter(columns["knowledge_source_id"].foreign_keys)).target_fullname == (
        "knowledge_sources.knowledge_source_id"
    )


def test_new_models_share_project_metadata() -> None:
    for model in (
        IssueCategory,
        AuthorityDirectoryEntry,
        KnowledgeSource,
        KnowledgeRule,
        KnowledgeRuleSource,
    ):
        assert model.metadata is DatabaseModelBase.metadata
