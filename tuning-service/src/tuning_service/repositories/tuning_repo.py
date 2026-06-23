"""调优研究数据访问层。"""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from platform_common.constants.error_codes import ErrorCode
from platform_common.exceptions.base import NotFoundError
from tuning_service.models import TuningStudy, TuningTrial


class TuningRepository:
    """调优研究仓储。"""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_study(self, study_id: uuid.UUID) -> TuningStudy | None:
        stmt = (
            select(TuningStudy)
            .options(selectinload(TuningStudy.trials))
            .where(TuningStudy.id == study_id)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def require_study(self, study_id: uuid.UUID) -> TuningStudy:
        study = await self.get_study(study_id)
        if study is None:
            raise NotFoundError(message="调优研究不存在", code=ErrorCode.NOT_FOUND)
        return study

    async def list_studies(self, page: int, page_size: int) -> tuple[list[TuningStudy], int]:
        total = (await self._session.execute(select(func.count()).select_from(TuningStudy))).scalar_one()
        stmt = (
            select(TuningStudy)
            .order_by(TuningStudy.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def create_study(self, study: TuningStudy) -> TuningStudy:
        self._session.add(study)
        await self._session.flush()
        return study

    async def update_study(self, study: TuningStudy) -> TuningStudy:
        await self._session.flush()
        return study

    async def list_trials(self, study_id: uuid.UUID) -> list[TuningTrial]:
        stmt = (
            select(TuningTrial)
            .where(TuningTrial.study_id == study_id)
            .order_by(TuningTrial.trial_number)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_trial(self, trial_id: uuid.UUID) -> TuningTrial | None:
        result = await self._session.execute(select(TuningTrial).where(TuningTrial.id == trial_id))
        return result.scalar_one_or_none()
