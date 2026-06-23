"""训练任务业务逻辑。"""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from platform_common.api.response import PageMeta, PagedResponse
from platform_common.auth.rbac import require_permission
from platform_common.constants.error_codes import ErrorCode
from platform_common.exceptions.base import NotFoundError, ValidationError
from platform_common.utils.helpers import calc_total_pages
from training_service.models import TrainingJob
from training_service.repositories.training_repo import TrainingRepository
from training_service.schemas.training import (
    AlgorithmResponse,
    CheckpointResponse,
    TrainingJobCreate,
    TrainingJobResponse,
    TrainingMetricPoint,
)
from training_service.workers.training_tasks import run_training_job


class TrainingService:
    """训练任务编排服务。"""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repo = TrainingRepository(session)

    async def create_job(
        self, payload: TrainingJobCreate, user_id: uuid.UUID, permissions: list[str], token: str
    ) -> TrainingJobResponse:
        require_permission(permissions, "training:write")

        if payload.idempotency_key:
            existing = await self._repo.get_by_idempotency_key(payload.idempotency_key)
            if existing:
                return TrainingJobResponse.from_job(existing)

        algorithm = await self._repo.get_algorithm_by_name(payload.algorithm_name)
        if algorithm is None:
            raise NotFoundError(message=f"算法不存在: {payload.algorithm_name}", code=ErrorCode.NOT_FOUND)

        resume_checkpoint_path: str | None = None
        resume_from_epoch = 0
        if payload.resume_checkpoint_id:
            checkpoint = await self._repo.get_checkpoint(payload.resume_checkpoint_id)
            if checkpoint is None:
                raise NotFoundError(
                    message=f"检查点不存在: {payload.resume_checkpoint_id}",
                    code=ErrorCode.NOT_FOUND,
                )
            if payload.dataset_version_id != checkpoint.job.dataset_version_id:
                raise ValidationError(message="续训检查点与当前数据集版本不匹配")
            resume_checkpoint_path = checkpoint.storage_path
            resume_from_epoch = checkpoint.epoch

        total_epochs = payload.hyperparameters.get("epochs") if payload.algorithm_name == "mlp_classifier" else 1

        job = TrainingJob(
            id=uuid.uuid4(),
            name=payload.name,
            algorithm_id=algorithm.id,
            dataset_version_id=payload.dataset_version_id,
            feature_pipeline_id=payload.feature_pipeline_id,
            target_column=payload.target_column,
            hyperparameters=payload.hyperparameters,
            resource_config=payload.resource_config,
            status="pending",
            total_epochs=total_epochs,
            idempotency_key=payload.idempotency_key,
            created_by=user_id,
        )
        job = await self._repo.create_job(job)

        config = {
            "algorithm_name": payload.algorithm_name,
            "dataset_version_id": str(payload.dataset_version_id),
            "target_column": payload.target_column,
            "feature_columns": payload.feature_columns,
            "hyperparameters": payload.hyperparameters,
            "token": token,
            "resume_checkpoint_path": resume_checkpoint_path,
            "resume_from_epoch": resume_from_epoch,
        }
        task = run_training_job.delay(str(job.id), json.dumps(config, ensure_ascii=False))
        job.celery_task_id = task.id
        job = await self._repo.update_job(job)
        await self._session.commit()

        return TrainingJobResponse.from_job(job)

    async def list_jobs(
        self, page: int, page_size: int, permissions: list[str], status: str | None = None
    ) -> PagedResponse[TrainingJobResponse]:
        require_permission(permissions, "training:read")
        items, total = await self._repo.list_jobs(page, page_size, status=status)
        return PagedResponse(
            items=[TrainingJobResponse.from_job(j) for j in items],
            meta=PageMeta(
                page=page,
                page_size=page_size,
                total=total,
                total_pages=calc_total_pages(total, page_size),
            ),
        )

    async def get_job(self, job_id: uuid.UUID, permissions: list[str]) -> TrainingJobResponse:
        require_permission(permissions, "training:read")
        job = await self._repo.require_job(job_id)
        return TrainingJobResponse.from_job(job)

    async def cancel_job(self, job_id: uuid.UUID, permissions: list[str]) -> TrainingJobResponse:
        require_permission(permissions, "training:manage")
        job = await self._repo.require_job(job_id)
        if job.status in {"completed", "failed", "cancelled"}:
            raise ValidationError(message=f"任务已结束，无法取消: {job.status}")
        job.status = "cancelled"
        job.completed_at = datetime.now(UTC)
        job = await self._repo.update_job(job)
        await self._session.commit()
        return TrainingJobResponse.from_job(job)

    async def resume_job(
        self, job_id: uuid.UUID, user_id: uuid.UUID, permissions: list[str], token: str
    ) -> TrainingJobResponse:
        require_permission(permissions, "training:manage")
        old_job = await self._repo.require_job(job_id)
        checkpoints = await self._repo.get_checkpoints(job_id)
        if not checkpoints:
            raise ValidationError(message="该任务没有可用检查点，无法续训")

        latest = checkpoints[-1]
        payload = TrainingJobCreate(
            name=f"{old_job.name}-续训",
            algorithm_name=old_job.algorithm.name,
            dataset_version_id=old_job.dataset_version_id,
            feature_pipeline_id=old_job.feature_pipeline_id,
            target_column=old_job.target_column,
            hyperparameters=old_job.hyperparameters,
            resource_config=old_job.resource_config,
            resume_checkpoint_id=latest.id,
        )
        return await self.create_job(payload, user_id, permissions, token)

    async def list_metrics(
        self, job_id: uuid.UUID, permissions: list[str]
    ) -> list[TrainingMetricPoint]:
        require_permission(permissions, "training:read")
        await self._repo.require_job(job_id)
        metrics = await self._repo.get_metrics(job_id)
        return [TrainingMetricPoint.model_validate(m) for m in metrics]

    async def list_checkpoints(
        self, job_id: uuid.UUID, permissions: list[str]
    ) -> list[CheckpointResponse]:
        require_permission(permissions, "training:read")
        await self._repo.require_job(job_id)
        checkpoints = await self._repo.get_checkpoints(job_id)
        return [CheckpointResponse.model_validate(c) for c in checkpoints]

    async def list_algorithms(
        self, page: int, page_size: int, permissions: list[str], category: str | None = None
    ) -> PagedResponse[AlgorithmResponse]:
        require_permission(permissions, "training:read")
        items, total = await self._repo.list_algorithms(page, page_size, category=category)
        return PagedResponse(
            items=[AlgorithmResponse.model_validate(a) for a in items],
            meta=PageMeta(
                page=page,
                page_size=page_size,
                total=total,
                total_pages=calc_total_pages(total, page_size),
            ),
        )

    async def get_algorithm(self, name: str, permissions: list[str]) -> AlgorithmResponse:
        require_permission(permissions, "training:read")
        algo = await self._repo.get_algorithm_by_name(name)
        if algo is None:
            raise NotFoundError(message=f"算法不存在: {name}", code=ErrorCode.NOT_FOUND)
        return AlgorithmResponse.model_validate(algo)
