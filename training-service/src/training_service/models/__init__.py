"""训练引擎 ORM 模型。"""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from platform_common.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Algorithm(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """算法元数据（与 algorithm-zoo 同步）。"""

    __tablename__ = "algorithms"
    __table_args__ = {"schema": "training"}

    name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(256), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    framework: Mapped[str] = mapped_column(String(32), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    parameter_schema: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    is_active: Mapped[bool] = mapped_column(default=True)


class TrainingJob(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """训练任务。"""

    __tablename__ = "training_jobs"
    __table_args__ = {"schema": "training"}

    name: Mapped[str] = mapped_column(String(256), nullable=False)
    algorithm_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("training.algorithms.id"))
    dataset_version_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    feature_pipeline_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    target_column: Mapped[str] = mapped_column(String(128), nullable=False)
    hyperparameters: Mapped[dict] = mapped_column(JSONB, default=dict)
    resource_config: Mapped[dict] = mapped_column(JSONB, default=dict)
    status: Mapped[str] = mapped_column(String(32), default="pending")
    celery_task_id: Mapped[str | None] = mapped_column(String(256))
    progress: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0)
    current_epoch: Mapped[int] = mapped_column(Integer, default=0)
    total_epochs: Mapped[int | None] = mapped_column(Integer)
    error_message: Mapped[str | None] = mapped_column(Text)
    output_model_path: Mapped[str | None] = mapped_column(String(1024))
    final_metrics: Mapped[dict | None] = mapped_column(JSONB)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), unique=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    algorithm: Mapped[Algorithm] = relationship(lazy="selectin")
    metrics: Mapped[list["TrainingMetric"]] = relationship(back_populates="job", lazy="selectin")
    checkpoints: Mapped[list["TrainingCheckpoint"]] = relationship(back_populates="job", lazy="selectin")


class TrainingMetric(Base, UUIDPrimaryKeyMixin):
    """训练指标时序记录。"""

    __tablename__ = "training_metrics"
    __table_args__ = {"schema": "training"}

    training_job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("training.training_jobs.id"), index=True
    )
    epoch: Mapped[int | None] = mapped_column(Integer)
    step: Mapped[int | None] = mapped_column(Integer)
    metric_name: Mapped[str] = mapped_column(String(64), nullable=False)
    metric_value: Mapped[float] = mapped_column(nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    job: Mapped[TrainingJob] = relationship(back_populates="metrics")


class TrainingCheckpoint(Base, UUIDPrimaryKeyMixin):
    """训练检查点。"""

    __tablename__ = "training_checkpoints"
    __table_args__ = {"schema": "training"}

    training_job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("training.training_jobs.id"), index=True
    )
    epoch: Mapped[int] = mapped_column(Integer, nullable=False)
    step: Mapped[int | None] = mapped_column(Integer)
    storage_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    metrics_snapshot: Mapped[dict | None] = mapped_column(JSONB)
    is_best: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    job: Mapped[TrainingJob] = relationship(back_populates="checkpoints")
