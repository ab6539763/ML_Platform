"""训练任务数据访问层。"""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from platform_common.constants.error_codes import ErrorCode
from platform_common.exceptions.base import NotFoundError
from training_service.models import Algorithm, TrainingCheckpoint, TrainingJob, TrainingMetric


class TrainingRepository:
    """训练任务仓储。"""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_algorithm_by_name(self, name: str) -> Algorithm | None:
        stmt = select(Algorithm).where(Algorithm.name == name, Algorithm.is_active.is_(True))
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_algorithms(
        self, page: int, page_size: int, category: str | None = None
    ) -> tuple[list[Algorithm], int]:
        filters = [Algorithm.is_active.is_(True)]
        if category:
            filters.append(Algorithm.category == category)
        count_stmt = select(func.count()).select_from(Algorithm).where(*filters)
        total = (await self._session.execute(count_stmt)).scalar_one()
        stmt = (
            select(Algorithm)
            .where(*filters)
            .order_by(Algorithm.display_name)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_job(self, job_id: uuid.UUID) -> TrainingJob | None:
        stmt = (
            select(TrainingJob)
            .options(
                selectinload(TrainingJob.algorithm),
                selectinload(TrainingJob.metrics),
                selectinload(TrainingJob.checkpoints),
            )
            .where(TrainingJob.id == job_id)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def require_job(self, job_id: uuid.UUID) -> TrainingJob:
        job = await self.get_job(job_id)
        if job is None:
            raise NotFoundError(message="训练任务不存在", code=ErrorCode.NOT_FOUND)
        return job

    async def get_checkpoint(self, checkpoint_id: uuid.UUID) -> TrainingCheckpoint | None:
        stmt = (
            select(TrainingCheckpoint)
            .options(selectinload(TrainingCheckpoint.job).selectinload(TrainingJob.algorithm))
            .where(TrainingCheckpoint.id == checkpoint_id)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_idempotency_key(self, key: str) -> TrainingJob | None:
        stmt = (
            select(TrainingJob)
            .options(selectinload(TrainingJob.algorithm))
            .where(TrainingJob.idempotency_key == key)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_jobs(
        self, page: int, page_size: int, status: str | None = None
    ) -> tuple[list[TrainingJob], int]:
        filters = []
        if status:
            filters.append(TrainingJob.status == status)
        count_stmt = select(func.count()).select_from(TrainingJob)
        if filters:
            count_stmt = count_stmt.where(*filters)
        total = (await self._session.execute(count_stmt)).scalar_one()
        stmt = select(TrainingJob).options(selectinload(TrainingJob.algorithm))
        if filters:
            stmt = stmt.where(*filters)
        stmt = stmt.order_by(TrainingJob.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def create_job(self, job: TrainingJob) -> TrainingJob:
        self._session.add(job)
        await self._session.flush()
        await self._session.refresh(job, attribute_names=["algorithm"])
        return job

    async def update_job(self, job: TrainingJob) -> TrainingJob:
        await self._session.flush()
        await self._session.refresh(job, attribute_names=["algorithm"])
        return job

    async def get_metrics(self, job_id: uuid.UUID, metric_name: str | None = None) -> list[TrainingMetric]:
        stmt = select(TrainingMetric).where(TrainingMetric.training_job_id == job_id)
        if metric_name:
            stmt = stmt.where(TrainingMetric.metric_name == metric_name)
        stmt = stmt.order_by(TrainingMetric.recorded_at)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_checkpoints(self, job_id: uuid.UUID) -> list[TrainingCheckpoint]:
        stmt = (
            select(TrainingCheckpoint)
            .where(TrainingCheckpoint.training_job_id == job_id)
            .order_by(TrainingCheckpoint.epoch)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
