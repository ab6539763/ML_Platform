"""Initial training schema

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
    op.execute("CREATE SCHEMA IF NOT EXISTS training")

    op.create_table(
        "algorithms",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(128), nullable=False, unique=True),
        sa.Column("display_name", sa.String(256), nullable=False),
        sa.Column("category", sa.String(64), nullable=False),
        sa.Column("framework", sa.String(32), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("parameter_schema", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("is_active", sa.Boolean(), server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
        schema="training",
    )

    op.create_table(
        "training_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(256), nullable=False),
        sa.Column("algorithm_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("training.algorithms.id"), nullable=False),
        sa.Column("dataset_version_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("feature_pipeline_id", postgresql.UUID(as_uuid=True)),
        sa.Column("target_column", sa.String(128), nullable=False),
        sa.Column("hyperparameters", postgresql.JSONB(), server_default="{}"),
        sa.Column("resource_config", postgresql.JSONB(), server_default="{}"),
        sa.Column("status", sa.String(32), server_default="pending"),
        sa.Column("celery_task_id", sa.String(256)),
        sa.Column("progress", sa.Numeric(5, 2), server_default="0"),
        sa.Column("current_epoch", sa.Integer(), server_default="0"),
        sa.Column("total_epochs", sa.Integer()),
        sa.Column("error_message", sa.Text()),
        sa.Column("output_model_path", sa.String(1024)),
        sa.Column("final_metrics", postgresql.JSONB()),
        sa.Column("idempotency_key", sa.String(128), unique=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
        schema="training",
    )

    op.create_table(
        "training_metrics",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("training_job_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("training.training_jobs.id"), nullable=False),
        sa.Column("epoch", sa.Integer()),
        sa.Column("step", sa.Integer()),
        sa.Column("metric_name", sa.String(64), nullable=False),
        sa.Column("metric_value", sa.Float(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        schema="training",
    )
    op.create_index("ix_training_metrics_job_id", "training_metrics", ["training_job_id"], schema="training")

    op.create_table(
        "training_checkpoints",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("training_job_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("training.training_jobs.id"), nullable=False),
        sa.Column("epoch", sa.Integer(), nullable=False),
        sa.Column("step", sa.Integer()),
        sa.Column("storage_path", sa.String(1024), nullable=False),
        sa.Column("metrics_snapshot", postgresql.JSONB()),
        sa.Column("is_best", sa.Boolean(), server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        schema="training",
    )
    op.create_index("ix_training_checkpoints_job_id", "training_checkpoints", ["training_job_id"], schema="training")


def downgrade() -> None:
    op.drop_table("training_checkpoints", schema="training")
    op.drop_table("training_metrics", schema="training")
    op.drop_table("training_jobs", schema="training")
    op.drop_table("algorithms", schema="training")
    op.execute("DROP SCHEMA IF EXISTS training CASCADE")
