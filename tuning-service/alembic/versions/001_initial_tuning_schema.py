"""Initial tuning schema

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
    op.execute("CREATE SCHEMA IF NOT EXISTS tuning")

    op.create_table(
        "tuning_studies",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(256), nullable=False),
        sa.Column("algorithm_name", sa.String(128), nullable=False),
        sa.Column("dataset_version_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("target_column", sa.String(128), nullable=False),
        sa.Column("search_space", postgresql.JSONB(), nullable=False),
        sa.Column("base_hyperparameters", postgresql.JSONB(), server_default="{}"),
        sa.Column("sampler", sa.String(32), server_default="tpe"),
        sa.Column("direction", sa.String(16), server_default="maximize"),
        sa.Column("n_trials", sa.Integer(), server_default="20"),
        sa.Column("n_parallel", sa.Integer(), server_default="1"),
        sa.Column("pruner", sa.String(32)),
        sa.Column("objective_metric", sa.String(64), server_default="val_accuracy"),
        sa.Column("status", sa.String(32), server_default="pending"),
        sa.Column("best_trial_id", postgresql.UUID(as_uuid=True)),
        sa.Column("best_value", sa.Float()),
        sa.Column("experiment_id", postgresql.UUID(as_uuid=True)),
        sa.Column("error_message", sa.Text()),
        sa.Column("celery_task_id", sa.String(256)),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
        schema="tuning",
    )

    op.create_table(
        "tuning_trials",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("study_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("tuning.tuning_studies.id"), nullable=False),
        sa.Column("trial_number", sa.Integer(), nullable=False),
        sa.Column("params", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("value", sa.Float()),
        sa.Column("state", sa.String(32), server_default="running"),
        sa.Column("training_job_id", postgresql.UUID(as_uuid=True)),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("study_id", "trial_number", name="uq_tuning_trial_number"),
        schema="tuning",
    )
    op.create_index("ix_tuning_trials_study_id", "tuning_trials", ["study_id"], schema="tuning")


def downgrade() -> None:
    op.drop_table("tuning_trials", schema="tuning")
    op.drop_table("tuning_studies", schema="tuning")
    op.execute("DROP SCHEMA IF EXISTS tuning CASCADE")
