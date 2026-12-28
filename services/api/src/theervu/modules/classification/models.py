"""Database models for issue classification."""

import uuid

from sqlalchemy import Boolean, ForeignKey, Index, String, UniqueConstraint, Uuid, false
from sqlalchemy.orm import Mapped, mapped_column

from theervu.core.database_model_base import DatabaseModelBase
from theervu.core.database_model_mixins import TimestampMixin


class IssueCategory(TimestampMixin, DatabaseModelBase):
    """A jurisdiction-scoped issue category with optional parent category."""

    __tablename__ = "classification_issue_categories"
    __table_args__ = (
        UniqueConstraint(
            "jurisdiction_code",
            "category_code",
            name="uq_classification_issue_categories_jurisdiction_code",
        ),
        Index("ix_classification_issue_categories_parent", "parent_category_id"),
    )

    issue_category_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    parent_category_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("classification_issue_categories.issue_category_id"),
        nullable=True,
    )
    jurisdiction_code: Mapped[str] = mapped_column(String(32), nullable=False)
    category_code: Mapped[str] = mapped_column(String(100), nullable=False)
    category_name_en: Mapped[str] = mapped_column(String(200), nullable=False)
    category_name_ta: Mapped[str] = mapped_column(String(200), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=false()
    )
