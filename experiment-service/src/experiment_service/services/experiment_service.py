"""实验跟踪业务逻辑。"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from experiment_service.core.config import ExperimentSettings, get_settings
from experiment_service.models import Experiment, ExperimentMetric, ExperimentRun
from experiment_service.repositories.experiment_repo import ExperimentRepository
from experiment_service.schemas.experiment import (
    ExperimentCompareRequest,
    ExperimentCompareResponse,
    ExperimentCreate,
    ExperimentResponse,
    ExperimentRunCreate,
    ExperimentRunFinish,
    ExperimentRunResponse,
    MetricLogRequest,
    MetricPointResponse,
)
from experiment_service.services import mlflow_sync
from platform_common.api.response import PageMeta, PagedResponse
from platform_common.auth.rbac import require_permission
from platform_common.exceptions.base import ValidationError
from platform_common.utils.helpers import calc_total_pages


class ExperimentService:
    """实验跟踪服务。"""

    def __init__(self, session: AsyncSession, settings: ExperimentSettings | None = None) -> None:
        self._session = session
        self._settings = settings or get_settings()
        self._repo = ExperimentRepository(session)

    async def create_experiment(
        self, payload: ExperimentCreate, user_id: uuid.UUID, permissions: list[str]
    ) -> ExperimentResponse:
        require_permission(permissions, "experiment:write")

        mlflow_id: str | None = None
        try:
            mlflow_id = mlflow_sync.create_mlflow_experiment(
                payload.name, self._settings.mlflow_tracking_uri
            )
        except Exception:
            mlflow_id = None

        experiment = Experiment(
            id=uuid.uuid4(),
            name=payload.name,
            description=payload.description,
            mlflow_experiment_id=mlflow_id,
            tags=payload.tags,
            created_by=user_id,
        )
        experiment = await self._repo.create_experiment(experiment)
        await self._session.commit()
        return ExperimentResponse.model_validate(experiment)

    async def list_experiments(
        self, page: int, page_size: int, permissions: list[str]
    ) -> PagedResponse[ExperimentResponse]:
        require_permission(permissions, "experiment:read")
        items, total = await self._repo.list_experiments(page, page_size)
        return PagedResponse(
            items=[ExperimentResponse.model_validate(e) for e in items],
            meta=PageMeta(
                page=page,
                page_size=page_size,
                total=total,
                total_pages=calc_total_pages(total, page_size),
            ),
        )

    async def get_experiment(self, experiment_id: uuid.UUID, permissions: list[str]) -> ExperimentResponse:
        require_permission(permissions, "experiment:read")
        experiment = await self._repo.require_experiment(experiment_id)
        return ExperimentResponse.model_validate(experiment)

    async def create_run(
        self,
        experiment_id: uuid.UUID,
        payload: ExperimentRunCreate,
        permissions: list[str],
    ) -> ExperimentRunResponse:
        require_permission(permissions, "experiment:write")
        experiment = await self._repo.require_experiment(experiment_id)

        mlflow_run_id: str | None = None
        artifact_uri: str | None = None
        if experiment.mlflow_experiment_id:
            try:
                mlflow_run_id, artifact_uri = mlflow_sync.start_mlflow_run(
                    experiment.mlflow_experiment_id,
                    self._settings.mlflow_tracking_uri,
                    run_name=payload.name,
                    tags=payload.tags,
                )
                if payload.params:
                    mlflow_sync.log_mlflow_params(payload.params)
            except Exception:
                mlflow_run_id = None

        run = ExperimentRun(
            id=uuid.uuid4(),
            experiment_id=experiment_id,
            name=payload.name,
            mlflow_run_id=mlflow_run_id,
            training_job_id=payload.training_job_id,
            status="running",
            params=payload.params,
            tags=payload.tags,
            artifact_uri=artifact_uri,
        )
        run = await self._repo.create_run(run)
        await self._session.commit()
        return ExperimentRunResponse.model_validate(run)

    async def list_runs(
        self, experiment_id: uuid.UUID, permissions: list[str]
    ) -> list[ExperimentRunResponse]:
        require_permission(permissions, "experiment:read")
        await self._repo.require_experiment(experiment_id)
        runs = await self._repo.list_runs(experiment_id)
        return [ExperimentRunResponse.model_validate(r) for r in runs]

    async def log_metric(
        self, run_id: uuid.UUID, payload: MetricLogRequest, permissions: list[str]
    ) -> MetricPointResponse:
        require_permission(permissions, "experiment:write")
        run = await self._repo.require_run(run_id)

        if run.mlflow_run_id:
            try:
                mlflow_sync.log_mlflow_metric(payload.key, payload.value, payload.step)
            except Exception:
                pass

        metric = ExperimentMetric(
            run_id=run_id,
            key=payload.key,
            value=payload.value,
            step=payload.step,
        )
        metric = await self._repo.add_metric(metric)
        await self._session.commit()
        return MetricPointResponse.model_validate(metric)

    async def finish_run(
        self, run_id: uuid.UUID, payload: ExperimentRunFinish, permissions: list[str]
    ) -> ExperimentRunResponse:
        require_permission(permissions, "experiment:write")
        run = await self._repo.require_run(run_id)
        if run.status != "running":
            raise ValidationError(message=f"运行已结束: {run.status}")

        if run.mlflow_run_id:
            try:
                status = "FINISHED" if payload.status == "finished" else "FAILED"
                mlflow_sync.end_mlflow_run(status=status)
            except Exception:
                pass

        run.status = payload.status
        run.ended_at = datetime.now(UTC)
        await self._session.commit()
        await self._session.refresh(run)
        return ExperimentRunResponse.model_validate(run)

    async def compare_runs(
        self, payload: ExperimentCompareRequest, permissions: list[str]
    ) -> ExperimentCompareResponse:
        require_permission(permissions, "experiment:read")
        runs = await self._repo.get_runs_by_ids(payload.run_ids)
        if len(runs) < 2:
            raise ValidationError(message="至少需要两个有效的实验运行")

        metric_keys: set[str] = set()
        for run in runs:
            for m in run.metrics:
                metric_keys.add(m.key)
        if payload.metrics:
            metric_keys = metric_keys.intersection(set(payload.metrics))

        table: dict[str, dict[str, float | None]] = {}
        for key in sorted(metric_keys):
            table[key] = {}
            for run in runs:
                values = [m.value for m in run.metrics if m.key == key]
                table[key][str(run.id)] = values[-1] if values else None

        return ExperimentCompareResponse(
            runs=[ExperimentRunResponse.model_validate(r) for r in runs],
            metric_table=table,
        )

    async def get_run_metrics(
        self, run_id: uuid.UUID, permissions: list[str]
    ) -> list[MetricPointResponse]:
        require_permission(permissions, "experiment:read")
        run = await self._repo.require_run(run_id)
        return [MetricPointResponse.model_validate(m) for m in run.metrics]
