"""实验数据访问层。"""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from platform_common.constants.error_codes import ErrorCode
from platform_common.exceptions.base import NotFoundError
from experiment_service.models import Experiment, ExperimentMetric, ExperimentRun


class ExperimentRepository:
    """实验仓储。"""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create_experiment(self, experiment: Experiment) -> Experiment:
        self._session.add(experiment)
        await self._session.flush()
        return experiment

    async def get_experiment(self, experiment_id: uuid.UUID) -> Experiment | None:
        result = await self._session.execute(
            select(Experiment).where(Experiment.id == experiment_id)
        )
        return result.scalar_one_or_none()

    async def require_experiment(self, experiment_id: uuid.UUID) -> Experiment:
        exp = await self.get_experiment(experiment_id)
        if exp is None:
            raise NotFoundError(message="实验不存在", code=ErrorCode.NOT_FOUND)
        return exp

    async def list_experiments(self, page: int, page_size: int) -> tuple[list[Experiment], int]:
        total = (await self._session.execute(select(func.count()).select_from(Experiment))).scalar_one()
        stmt = (
            select(Experiment)
            .order_by(Experiment.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def create_run(self, run: ExperimentRun) -> ExperimentRun:
        self._session.add(run)
        await self._session.flush()
        return run

    async def get_run(self, run_id: uuid.UUID) -> ExperimentRun | None:
        stmt = (
            select(ExperimentRun)
            .options(selectinload(ExperimentRun.metrics))
            .where(ExperimentRun.id == run_id)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def require_run(self, run_id: uuid.UUID) -> ExperimentRun:
        run = await self.get_run(run_id)
        if run is None:
            raise NotFoundError(message="实验运行不存在", code=ErrorCode.NOT_FOUND)
        return run

    async def list_runs(self, experiment_id: uuid.UUID) -> list[ExperimentRun]:
        stmt = (
            select(ExperimentRun)
            .options(selectinload(ExperimentRun.metrics))
            .where(ExperimentRun.experiment_id == experiment_id)
            .order_by(ExperimentRun.started_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def add_metric(self, metric: ExperimentMetric) -> ExperimentMetric:
        self._session.add(metric)
        await self._session.flush()
        return metric

    async def get_runs_by_ids(self, run_ids: list[uuid.UUID]) -> list[ExperimentRun]:
        stmt = (
            select(ExperimentRun)
            .options(selectinload(ExperimentRun.metrics))
            .where(ExperimentRun.id.in_(run_ids))
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
