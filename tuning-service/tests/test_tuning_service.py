"""超参优化服务单元测试。"""

import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tuning_service.models import TuningStudy
from tuning_service.schemas.tuning import TuningStudyCreate
from tuning_service.services.tuning_service import TuningService


@pytest.mark.asyncio
async def test_create_study_dispatches_celery():
    session = AsyncMock()
    session.commit = AsyncMock()
    service = TuningService(session)

    async def _save_study(study):
        study.created_at = datetime.now(UTC)
        return study

    with patch.object(service._repo, "create_study", AsyncMock(side_effect=_save_study)):
        with patch.object(service._repo, "update_study", AsyncMock(side_effect=_save_study)):
            with patch("tuning_service.services.tuning_service.run_tuning_study") as mock_task:
                mock_task.delay.return_value = MagicMock(id="celery-1")
                payload = TuningStudyCreate(
                    name="rf-tuning",
                    algorithm_name="random_forest_classifier",
                    dataset_version_id=uuid.uuid4(),
                    target_column="label",
                    search_space={
                        "n_estimators": {"type": "int", "low": 10, "high": 20, "step": 5},
                    },
                    n_trials=3,
                )
                result = await service.create_study(
                    payload,
                    user_id=uuid.uuid4(),
                    permissions=["tuning:write"],
                    token="token",
                )

    assert result.name == "rf-tuning"
    mock_task.delay.assert_called_once()
