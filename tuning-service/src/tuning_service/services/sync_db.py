"""同步数据库工具（供 Celery Worker 使用）。"""

import os
import uuid
from datetime import UTC, datetime

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from tuning_service.models import TuningStudy, TuningTrial


def get_sync_session_factory():
    url = os.getenv("DATABASE_URL", "postgresql+asyncpg://mlops:mlops@localhost:5432/mlops")
    sync_url = url.replace("+asyncpg", "+psycopg2")
    engine = create_engine(sync_url, pool_pre_ping=True)
    return sessionmaker(bind=engine, expire_on_commit=False)


def update_study_status(
    session: Session,
    study_id: str,
    status: str,
    *,
    best_trial_id: str | None = None,
    best_value: float | None = None,
    error_message: str | None = None,
) -> None:
    study = session.get(TuningStudy, uuid.UUID(study_id))
    if study is None:
        return
    study.status = status
    if best_trial_id is not None:
        study.best_trial_id = uuid.UUID(best_trial_id)
    if best_value is not None:
        study.best_value = best_value
    if error_message is not None:
        study.error_message = error_message
    if status == "running" and study.started_at is None:
        study.started_at = datetime.now(UTC)
    if status in {"completed", "failed", "cancelled"}:
        study.completed_at = datetime.now(UTC)
    session.commit()


def save_trial(
    session: Session,
    study_id: str,
    trial_number: int,
    params: dict,
    *,
    value: float | None = None,
    state: str = "running",
    trial_id: str | None = None,
) -> str:
    if trial_id:
        trial = session.get(TuningTrial, uuid.UUID(trial_id))
        if trial:
            trial.params = params
            trial.value = value
            trial.state = state
            if state in {"complete", "failed", "pruned"}:
                trial.completed_at = datetime.now(UTC)
            session.commit()
            return str(trial.id)

    trial = TuningTrial(
        id=uuid.uuid4(),
        study_id=uuid.UUID(study_id),
        trial_number=trial_number,
        params=params,
        value=value,
        state=state,
        started_at=datetime.now(UTC),
    )
    session.add(trial)
    session.commit()
    return str(trial.id)


def get_study_config(session: Session, study_id: str) -> TuningStudy | None:
    return session.get(TuningStudy, uuid.UUID(study_id))
