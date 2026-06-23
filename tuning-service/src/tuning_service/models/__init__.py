"""超参优化 ORM 模型。"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from platform_common.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class TuningStudy(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Optuna 调优研究。"""

    __tablename__ = "tuning_studies"
    __table_args__ = {"schema": "tuning"}

    name: Mapped[str] = mapped_column(String(256), nullable=False)
    algorithm_name: Mapped[str] = mapped_column(String(128), nullable=False)
    dataset_version_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    target_column: Mapped[str] = mapped_column(String(128), nullable=False)
    search_space: Mapped[dict] = mapped_column(JSONB, nullable=False)
    base_hyperparameters: Mapped[dict] = mapped_column(JSONB, default=dict)
    sampler: Mapped[str] = mapped_column(String(32), default="tpe")
    direction: Mapped[str] = mapped_column(String(16), default="maximize")
    n_trials: Mapped[int] = mapped_column(Integer, default=20)
    n_parallel: Mapped[int] = mapped_column(Integer, default=1)
    pruner: Mapped[str | None] = mapped_column(String(32))
    objective_metric: Mapped[str] = mapped_column(String(64), default="val_accuracy")
    status: Mapped[str] = mapped_column(String(32), default="pending")
    best_trial_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    best_value: Mapped[float | None] = mapped_column(Float)
    experiment_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    error_message: Mapped[str | None] = mapped_column(Text)
    celery_task_id: Mapped[str | None] = mapped_column(String(256))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    trials: Mapped[list["TuningTrial"]] = relationship(back_populates="study", lazy="selectin")


class TuningTrial(Base, UUIDPrimaryKeyMixin):
    """单次调优试验。"""

    __tablename__ = "tuning_trials"
    __table_args__ = {"schema": "tuning"}

    study_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tuning.tuning_studies.id"), index=True
    )
    trial_number: Mapped[int] = mapped_column(Integer, nullable=False)
    params: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    value: Mapped[float | None] = mapped_column(Float)
    state: Mapped[str] = mapped_column(String(32), default="running")
    training_job_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    study: Mapped[TuningStudy] = relationship(back_populates="trials")
