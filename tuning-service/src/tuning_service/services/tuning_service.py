"""超参调优业务逻辑。"""

from __future__ import annotations

import json
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from platform_common.api.response import PageMeta, PagedResponse
from platform_common.auth.rbac import require_permission
from platform_common.constants.error_codes import ErrorCode
from platform_common.exceptions.base import NotFoundError, ValidationError
from platform_common.utils.helpers import calc_total_pages
from tuning_service.models import TuningStudy
from tuning_service.repositories.tuning_repo import TuningRepository
from tuning_service.schemas.tuning import (
    BestParamsResponse,
    TuningStudyCreate,
    TuningStudyResponse,
    TuningTrialResponse,
    TuningVisualizationResponse,
)
from tuning_service.workers.tuning_tasks import run_tuning_study


class TuningService:
    """超参调优编排服务。"""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repo = TuningRepository(session)

    async def create_study(
        self, payload: TuningStudyCreate, user_id: uuid.UUID, permissions: list[str], token: str
    ) -> TuningStudyResponse:
        require_permission(permissions, "tuning:write")

        search_space = {
            k: v.model_dump() if hasattr(v, "model_dump") else v
            for k, v in payload.search_space.items()
        }
        if not search_space:
            raise ValidationError(message="搜索空间不能为空")

        study = TuningStudy(
            id=uuid.uuid4(),
            name=payload.name,
            algorithm_name=payload.algorithm_name,
            dataset_version_id=payload.dataset_version_id,
            target_column=payload.target_column,
            search_space=search_space,
            base_hyperparameters=payload.base_hyperparameters,
            sampler=payload.sampler,
            direction=payload.direction,
            n_trials=payload.n_trials,
            n_parallel=payload.n_parallel,
            pruner=payload.pruner,
            objective_metric=payload.objective_metric,
            experiment_id=payload.experiment_id,
            status="pending",
            created_by=user_id,
        )
        study = await self._repo.create_study(study)

        config = {"token": token}
        task = run_tuning_study.delay(str(study.id), json.dumps(config, ensure_ascii=False))
        study.celery_task_id = task.id
        study = await self._repo.update_study(study)
        await self._session.commit()
        return TuningStudyResponse.from_study(study)

    async def list_studies(
        self, page: int, page_size: int, permissions: list[str]
    ) -> PagedResponse[TuningStudyResponse]:
        require_permission(permissions, "tuning:read")
        items, total = await self._repo.list_studies(page, page_size)
        return PagedResponse(
            items=[TuningStudyResponse.from_study(s) for s in items],
            meta=PageMeta(
                page=page,
                page_size=page_size,
                total=total,
                total_pages=calc_total_pages(total, page_size),
            ),
        )

    async def get_study(self, study_id: uuid.UUID, permissions: list[str]) -> TuningStudyResponse:
        require_permission(permissions, "tuning:read")
        study = await self._repo.require_study(study_id)
        return TuningStudyResponse.from_study(study)

    async def list_trials(
        self, study_id: uuid.UUID, permissions: list[str]
    ) -> list[TuningTrialResponse]:
        require_permission(permissions, "tuning:read")
        await self._repo.require_study(study_id)
        trials = await self._repo.list_trials(study_id)
        return [TuningTrialResponse.from_trial(t) for t in trials]

    async def get_best_params(
        self, study_id: uuid.UUID, permissions: list[str]
    ) -> BestParamsResponse:
        require_permission(permissions, "tuning:read")
        study = await self._repo.require_study(study_id)
        if study.best_trial_id is None:
            raise NotFoundError(message="尚未产生最优试验", code=ErrorCode.NOT_FOUND)

        trial = await self._repo.get_trial(study.best_trial_id)
        if trial is None:
            raise NotFoundError(message="最优试验记录不存在", code=ErrorCode.NOT_FOUND)

        merged = {**study.base_hyperparameters, **trial.params}
        return BestParamsResponse(
            study_id=study.id,
            trial_id=trial.id,
            trial_number=trial.trial_number,
            value=trial.value,
            params=merged,
        )

    async def get_visualization(
        self, study_id: uuid.UUID, permissions: list[str]
    ) -> TuningVisualizationResponse:
        require_permission(permissions, "tuning:read")
        study = await self._repo.require_study(study_id)
        trials = await self._repo.list_trials(study_id)

        history = [
            {"trial_number": t.trial_number, "value": t.value, "params": t.params}
            for t in trials
            if t.value is not None
        ]

        # 简化版重要性：按参数取值方差估算（完整 Optuna 分析在 Worker 侧完成）
        importances: dict[str, float] = {}
        if len(history) >= 2:
            keys = history[0]["params"].keys()
            for key in keys:
                values = [h["params"].get(key) for h in history if isinstance(h["params"].get(key), (int, float))]
                if len(values) >= 2:
                    mean = sum(values) / len(values)
                    variance = sum((v - mean) ** 2 for v in values) / len(values)
                    importances[key] = round(variance, 6)

        return TuningVisualizationResponse(
            optimization_history=history,
            param_importances=importances,
        )
