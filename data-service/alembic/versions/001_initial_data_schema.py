"""Initial data schema

Revision ID: 001
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS data")

    op.create_table(
        "datasets",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(256), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("format", sa.String(32), nullable=False),
        sa.Column("tags", postgresql.JSONB(), server_default="[]"),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
        schema="data",
    )
    op.create_index("idx_datasets_name", "datasets", ["name"], schema="data")

    op.create_table(
        "dataset_versions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("data.datasets.id"), nullable=False),
        sa.Column("version", sa.String(32), nullable=False),
        sa.Column("storage_path", sa.String(1024), nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger(), server_default="0"),
        sa.Column("row_count", sa.BigInteger()),
        sa.Column("column_count", sa.Integer()),
        sa.Column("schema_json", postgresql.JSONB()),
        sa.Column("checksum", sa.String(128)),
        sa.Column("parent_version_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("data.dataset_versions.id")),
        sa.Column("status", sa.String(32), server_default="pending"),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("dataset_id", "version", name="uq_dataset_version"),
        schema="data",
    )
    op.create_index("idx_dataset_versions_dataset_id", "dataset_versions", ["dataset_id"], schema="data")

    op.create_table(
        "dataset_statistics",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("dataset_version_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("data.dataset_versions.id"), unique=True, nullable=False),
        sa.Column("column_stats", postgresql.JSONB(), nullable=False),
        sa.Column("correlation_matrix", postgresql.JSONB()),
        sa.Column("summary", postgresql.JSONB()),
        sa.Column("computed_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        schema="data",
    )

    op.create_table(
        "data_quality_reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("dataset_version_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("data.dataset_versions.id"), unique=True, nullable=False),
        sa.Column("overall_score", sa.Numeric(5, 2)),
        sa.Column("issues", postgresql.JSONB(), nullable=False),
        sa.Column("recommendations", postgresql.JSONB()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        schema="data",
    )


def downgrade() -> None:
    op.drop_table("data_quality_reports", schema="data")
    op.drop_table("dataset_statistics", schema="data")
    op.drop_table("dataset_versions", schema="data")
    op.drop_table("datasets", schema="data")
    op.execute("DROP SCHEMA IF EXISTS data CASCADE")
