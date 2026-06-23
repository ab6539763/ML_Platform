"""同步数据库工具（供 Celery Worker 使用）。"""

import os
import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from training_service.models import TrainingCheckpoint, TrainingJob, TrainingMetric


def get_sync_session_factory():
    """获取同步 SQLAlchemy Session 工厂。"""
    url = os.getenv("DATABASE_URL", "postgresql+asyncpg://mlops:mlops@localhost:5432/mlops")
    sync_url = url.replace("+asyncpg", "+psycopg2")
    engine = create_engine(sync_url, pool_pre_ping=True)
    return sessionmaker(bind=engine, expire_on_commit=False)


def update_job_status(
    session: Session,
    job_id: str,
    status: str,
    *,
    progress: float | None = None,
    error_message: str | None = None,
    output_model_path: str | None = None,
    final_metrics: dict | None = None,
    current_epoch: int | None = None,
) -> None:
    """更新训练任务状态。"""
    job = session.get(TrainingJob, uuid.UUID(job_id))
    if job is None:
        return
    job.status = status
    if progress is not None:
        job.progress = Decimal(str(progress))
    if error_message is not None:
        job.error_message = error_message
    if output_model_path is not None:
        job.output_model_path = output_model_path
    if final_metrics is not None:
        job.final_metrics = final_metrics
    if current_epoch is not None:
        job.current_epoch = current_epoch
    if status == "running" and job.started_at is None:
        job.started_at = datetime.now(UTC)
    if status in {"completed", "failed", "cancelled"}:
        job.completed_at = datetime.now(UTC)
    session.commit()


def save_metric(
    session: Session,
    job_id: str,
    metric_name: str,
    metric_value: float,
    epoch: int | None = None,
    step: int | None = None,
) -> None:
    """保存训练指标。"""
    metric = TrainingMetric(
        training_job_id=uuid.UUID(job_id),
        metric_name=metric_name,
        metric_value=metric_value,
        epoch=epoch,
        step=step,
    )
    session.add(metric)
    session.commit()


def save_checkpoint(
    session: Session,
    job_id: str,
    epoch: int,
    storage_path: str,
    metrics: dict,
    is_best: bool = False,
) -> None:
    """保存训练检查点记录。"""
    cp = TrainingCheckpoint(
        training_job_id=uuid.UUID(job_id),
        epoch=epoch,
        storage_path=storage_path,
        metrics_snapshot=metrics,
        is_best=is_best,
    )
    session.add(cp)
    session.commit()
