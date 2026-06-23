"""训练服务单元测试。"""

import uuid
from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from training_service.models import Algorithm, TrainingJob
from training_service.schemas.training import TrainingJobCreate, TrainingJobResponse
from training_service.services.training_service import TrainingService


def _algorithm() -> Algorithm:
    return Algorithm(
        id=uuid.uuid4(),
        name="random_forest_classifier",
        display_name="随机森林分类",
        category="classic",
        framework="sklearn",
        description="测试算法",
        parameter_schema={},
        is_active=True,
    )


def _job(algo: Algorithm) -> TrainingJob:
    return TrainingJob(
        id=uuid.uuid4(),
        name="测试任务",
        algorithm_id=algo.id,
        algorithm=algo,
        dataset_version_id=uuid.uuid4(),
        target_column="label",
        hyperparameters={"n_estimators": 10},
        resource_config={"cpu_cores": 2},
        status="pending",
        progress=Decimal("0"),
        current_epoch=0,
        created_by=uuid.uuid4(),
        created_at=datetime.now(UTC),
    )


@pytest.mark.asyncio
async def test_create_job_dispatches_celery():
    session = AsyncMock()
    session.commit = AsyncMock()
    algo = _algorithm()
    service = TrainingService(session)

    async def _create_job(job):
        job.algorithm = algo
        job.progress = job.progress or Decimal("0")
        job.current_epoch = job.current_epoch or 0
        job.created_at = job.created_at or datetime.now(UTC)
        return job

    with (
        patch.object(service._repo, "get_algorithm_by_name", AsyncMock(return_value=algo)),
        patch.object(service._repo, "create_job", AsyncMock(side_effect=_create_job)),
        patch.object(service._repo, "update_job", AsyncMock(side_effect=_create_job)),
        patch("training_service.services.training_service.run_training_job") as mock_task,
    ):
        mock_task.delay.return_value = MagicMock(id="celery-task-1")
        payload = TrainingJobCreate(
            name="iris-train",
            algorithm_name="random_forest_classifier",
            dataset_version_id=uuid.uuid4(),
            target_column="label",
            hyperparameters={"n_estimators": 5},
        )
        result = await service.create_job(
            payload,
            user_id=uuid.uuid4(),
            permissions=["training:write"],
            token="test-token",
        )

    assert isinstance(result, TrainingJobResponse)
    assert result.algorithm_name == "random_forest_classifier"
    mock_task.delay.assert_called_once()


@pytest.mark.asyncio
async def test_list_algorithms_requires_permission():
    service = TrainingService(AsyncMock())
    with pytest.raises(Exception):
        await service.list_algorithms(1, 20, permissions=["dataset:read"])
