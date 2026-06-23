"""Initial experiment schema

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
    op.execute("CREATE SCHEMA IF NOT EXISTS experiment")

    op.create_table(
        "experiments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(256), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("mlflow_experiment_id", sa.String(64)),
        sa.Column("tags", postgresql.JSONB(), server_default="{}"),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
        schema="experiment",
    )

    op.create_table(
        "experiment_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("experiment_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("experiment.experiments.id"), nullable=False),
        sa.Column("name", sa.String(256)),
        sa.Column("mlflow_run_id", sa.String(64)),
        sa.Column("training_job_id", postgresql.UUID(as_uuid=True)),
        sa.Column("status", sa.String(32), server_default="running"),
        sa.Column("params", postgresql.JSONB(), server_default="{}"),
        sa.Column("tags", postgresql.JSONB(), server_default="{}"),
        sa.Column("artifact_uri", sa.String(1024)),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True)),
        schema="experiment",
    )
    op.create_index("ix_experiment_runs_experiment_id", "experiment_runs", ["experiment_id"], schema="experiment")

    op.create_table(
        "experiment_metrics",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("run_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("experiment.experiment_runs.id"), nullable=False),
        sa.Column("key", sa.String(128), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("step", sa.Integer(), server_default="0"),
        sa.Column("recorded_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        schema="experiment",
    )
    op.create_index("ix_experiment_metrics_run_key", "experiment_metrics", ["run_id", "key"], schema="experiment")


def downgrade() -> None:
    op.drop_table("experiment_metrics", schema="experiment")
    op.drop_table("experiment_runs", schema="experiment")
    op.drop_table("experiments", schema="experiment")
    op.execute("DROP SCHEMA IF EXISTS experiment CASCADE")
