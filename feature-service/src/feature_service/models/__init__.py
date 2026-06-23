"""SQLAlchemy ORM models for feature schema."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from platform_common.db.base import Base, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class FeatureSet(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    """Feature set definition."""

    __tablename__ = "feature_sets"
    __table_args__ = {"schema": "feature"}

    name: Mapped[str] = mapped_column(String(256), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    entity_key: Mapped[str | None] = mapped_column(String(128))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)

    definitions: Mapped[list["FeatureDefinition"]] = relationship(
        back_populates="feature_set", lazy="selectin"
    )


class FeatureDefinition(Base, UUIDPrimaryKeyMixin):
    """Individual feature definition."""

    __tablename__ = "feature_definitions"
    __table_args__ = {"schema": "feature"}

    feature_set_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("feature.feature_sets.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    dtype: Mapped[str] = mapped_column(String(32), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    transformation: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    feature_set: Mapped[FeatureSet] = relationship(back_populates="definitions")


class FeaturePipeline(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Feature engineering pipeline."""

    __tablename__ = "feature_pipelines"
    __table_args__ = {"schema": "feature"}

    name: Mapped[str] = mapped_column(String(256), nullable=False)
    feature_set_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("feature.feature_sets.id")
    )
    dataset_version_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    steps: Mapped[list] = mapped_column(JSONB, nullable=False)
    version: Mapped[str] = mapped_column(String(32), default="v1")
    status: Mapped[str] = mapped_column(String(32), default="draft")
    artifact_path: Mapped[str | None] = mapped_column(String(1024))
    output_columns: Mapped[list | None] = mapped_column(JSONB)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
