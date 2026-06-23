"""SQLAlchemy ORM models for data schema."""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from platform_common.db.base import Base, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Dataset(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    """Dataset metadata."""

    __tablename__ = "datasets"
    __table_args__ = {"schema": "data"}

    name: Mapped[str] = mapped_column(String(256), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    format: Mapped[str] = mapped_column(String(32), nullable=False)
    tags: Mapped[list] = mapped_column(JSONB, default=list)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)

    versions: Mapped[list["DatasetVersion"]] = relationship(
        back_populates="dataset",
        lazy="selectin",
        order_by="DatasetVersion.created_at.desc()",
    )


class DatasetVersion(Base, UUIDPrimaryKeyMixin):
    """Dataset version with storage reference."""

    __tablename__ = "dataset_versions"
    __table_args__ = {"schema": "data"}

    dataset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data.datasets.id"), nullable=False, index=True
    )
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, default=0)
    row_count: Mapped[int | None] = mapped_column(BigInteger)
    column_count: Mapped[int | None] = mapped_column(Integer)
    schema_json: Mapped[dict | None] = mapped_column(JSONB)
    checksum: Mapped[str | None] = mapped_column(String(128))
    parent_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data.dataset_versions.id")
    )
    status: Mapped[str] = mapped_column(String(32), default="pending")
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    dataset: Mapped[Dataset] = relationship(back_populates="versions")
    statistics: Mapped["DatasetStatistics | None"] = relationship(
        back_populates="version", uselist=False, lazy="selectin"
    )
    quality_report: Mapped["DataQualityReport | None"] = relationship(
        back_populates="version", uselist=False, lazy="selectin"
    )


class DatasetStatistics(Base, UUIDPrimaryKeyMixin):
    """Computed dataset statistics."""

    __tablename__ = "dataset_statistics"
    __table_args__ = {"schema": "data"}

    dataset_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data.dataset_versions.id"), unique=True, nullable=False
    )
    column_stats: Mapped[dict] = mapped_column(JSONB, nullable=False)
    correlation_matrix: Mapped[dict | None] = mapped_column(JSONB)
    summary: Mapped[dict | None] = mapped_column(JSONB)
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    version: Mapped[DatasetVersion] = relationship(back_populates="statistics")


class DataQualityReport(Base, UUIDPrimaryKeyMixin):
    """Data quality assessment report."""

    __tablename__ = "data_quality_reports"
    __table_args__ = {"schema": "data"}

    dataset_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data.dataset_versions.id"), unique=True, nullable=False
    )
    overall_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    issues: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    recommendations: Mapped[list | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    version: Mapped[DatasetVersion] = relationship(back_populates="quality_report")
