"""Initial feature schema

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
    op.execute("CREATE SCHEMA IF NOT EXISTS feature")

    op.create_table(
        "feature_sets",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(256), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("entity_key", sa.String(128)),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
        schema="feature",
    )

    op.create_table(
        "feature_definitions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("feature_set_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("feature.feature_sets.id"), nullable=False),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("dtype", sa.String(32), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("transformation", postgresql.JSONB()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("feature_set_id", "name", name="uq_feature_definition_name"),
        schema="feature",
    )

    op.create_table(
        "feature_pipelines",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(256), nullable=False),
        sa.Column("feature_set_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("feature.feature_sets.id")),
        sa.Column("dataset_version_id", postgresql.UUID(as_uuid=True)),
        sa.Column("steps", postgresql.JSONB(), nullable=False),
        sa.Column("version", sa.String(32), server_default="v1"),
        sa.Column("status", sa.String(32), server_default="draft"),
        sa.Column("artifact_path", sa.String(1024)),
        sa.Column("output_columns", postgresql.JSONB()),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        schema="feature",
    )


def downgrade() -> None:
    op.drop_table("feature_pipelines", schema="feature")
    op.drop_table("feature_definitions", schema="feature")
    op.drop_table("feature_sets", schema="feature")
    op.execute("DROP SCHEMA IF EXISTS feature CASCADE")
