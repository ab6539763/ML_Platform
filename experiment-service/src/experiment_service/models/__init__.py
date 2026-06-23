"""实验跟踪 ORM 模型。"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from platform_common.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Experiment(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """实验项目。"""

    __tablename__ = "experiments"
    __table_args__ = {"schema": "experiment"}

    name: Mapped[str] = mapped_column(String(256), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    mlflow_experiment_id: Mapped[str | None] = mapped_column(String(64))
    tags: Mapped[dict] = mapped_column(JSONB, default=dict)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)

    runs: Mapped[list["ExperimentRun"]] = relationship(back_populates="experiment", lazy="selectin")


class ExperimentRun(Base, UUIDPrimaryKeyMixin):
    """单次实验运行。"""

    __tablename__ = "experiment_runs"
    __table_args__ = {"schema": "experiment"}

    experiment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experiment.experiments.id"), index=True
    )
    name: Mapped[str | None] = mapped_column(String(256))
    mlflow_run_id: Mapped[str | None] = mapped_column(String(64))
    training_job_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    status: Mapped[str] = mapped_column(String(32), default="running")
    params: Mapped[dict] = mapped_column(JSONB, default=dict)
    tags: Mapped[dict] = mapped_column(JSONB, default=dict)
    artifact_uri: Mapped[str | None] = mapped_column(String(1024))
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    experiment: Mapped[Experiment] = relationship(back_populates="runs")
    metrics: Mapped[list["ExperimentMetric"]] = relationship(back_populates="run", lazy="selectin")


class ExperimentMetric(Base, UUIDPrimaryKeyMixin):
    """实验指标时序记录。"""

    __tablename__ = "experiment_metrics"
    __table_args__ = {"schema": "experiment"}

    run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experiment.experiment_runs.id"), index=True
    )
    key: Mapped[str] = mapped_column(String(128), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    step: Mapped[int] = mapped_column(Integer, default=0)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    run: Mapped[ExperimentRun] = relationship(back_populates="metrics")
