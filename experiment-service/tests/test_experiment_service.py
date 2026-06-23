"""实验跟踪服务单元测试。"""

import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, patch

import pytest

from experiment_service.schemas.experiment import ExperimentCreate, ExperimentRunCreate
from experiment_service.services.experiment_service import ExperimentService


@pytest.mark.asyncio
async def test_create_experiment():
    session = AsyncMock()
    session.commit = AsyncMock()
    service = ExperimentService(session)

    async def _save_experiment(exp):
        exp.created_at = datetime.now(UTC)
        return exp

    with patch.object(service._repo, "create_experiment", AsyncMock(side_effect=_save_experiment)):
        with patch(
            "experiment_service.services.experiment_service.mlflow_sync.create_mlflow_experiment",
            return_value="1",
        ):
            result = await service.create_experiment(
                ExperimentCreate(name="iris-exp", description="测试实验"),
                user_id=uuid.uuid4(),
                permissions=["experiment:write"],
            )

    assert result.name == "iris-exp"


@pytest.mark.asyncio
async def test_compare_requires_permission():
    service = ExperimentService(AsyncMock())
    with pytest.raises(Exception):
        await service.list_experiments(1, 20, permissions=["dataset:read"])
