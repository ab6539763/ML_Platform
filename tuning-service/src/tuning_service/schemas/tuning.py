"""超参优化 Pydantic 模型。"""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from tuning_service.models import TuningStudy, TuningTrial


class SearchSpaceParam(BaseModel):
    """搜索空间单参数定义。"""

    type: str = Field(description="int | float | categorical")
    low: float | int | None = None
    high: float | int | None = None
    step: float | int | None = None
    log: bool = False
    choices: list[Any] | None = None


class TuningStudyCreate(BaseModel):
    """创建调优研究请求。"""

    name: str = Field(min_length=1, max_length=256, description="研究名称")
    algorithm_name: str = Field(description="算法名称")
    dataset_version_id: uuid.UUID = Field(description="数据集版本 ID")
    target_column: str = Field(description="目标列名")
    search_space: dict[str, SearchSpaceParam | dict[str, Any]] = Field(description="搜索空间")
    base_hyperparameters: dict[str, Any] = Field(default_factory=dict, description="固定超参数")
    sampler: str = Field(default="tpe", description="采样器：grid | random | tpe")
    direction: str = Field(default="maximize", description="优化方向：maximize | minimize")
    n_trials: int = Field(default=10, ge=1, le=200, description="试验次数")
    n_parallel: int = Field(default=1, ge=1, le=8, description="并行度")
    pruner: str | None = Field(default=None, description="剪枝器：median | hyperband")
    objective_metric: str = Field(default="val_accuracy", description="优化目标指标")
    experiment_id: uuid.UUID | None = Field(default=None, description="关联实验 ID")


class TuningStudyResponse(BaseModel):
    """调优研究响应。"""

    id: uuid.UUID
    name: str
    algorithm_name: str
    dataset_version_id: uuid.UUID
    target_column: str
    search_space: dict[str, Any]
    base_hyperparameters: dict[str, Any]
    sampler: str
    direction: str
    n_trials: int
    n_parallel: int
    pruner: str | None
    objective_metric: str
    status: str
    best_trial_id: uuid.UUID | None
    best_value: float | None
    experiment_id: uuid.UUID | None
    error_message: str | None
    celery_task_id: str | None
    created_by: uuid.UUID
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime

    @classmethod
    def from_study(cls, study: TuningStudy) -> "TuningStudyResponse":
        return cls(
            id=study.id,
            name=study.name,
            algorithm_name=study.algorithm_name,
            dataset_version_id=study.dataset_version_id,
            target_column=study.target_column,
            search_space=study.search_space,
            base_hyperparameters=study.base_hyperparameters,
            sampler=study.sampler,
            direction=study.direction,
            n_trials=study.n_trials,
            n_parallel=study.n_parallel,
            pruner=study.pruner,
            objective_metric=study.objective_metric,
            status=study.status,
            best_trial_id=study.best_trial_id,
            best_value=study.best_value,
            experiment_id=study.experiment_id,
            error_message=study.error_message,
            celery_task_id=study.celery_task_id,
            created_by=study.created_by,
            started_at=study.started_at,
            completed_at=study.completed_at,
            created_at=study.created_at,
        )


class TuningTrialResponse(BaseModel):
    """调优试验响应。"""

    id: uuid.UUID
    study_id: uuid.UUID
    trial_number: int
    params: dict[str, Any]
    value: float | None
    state: str
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime

    @classmethod
    def from_trial(cls, trial: TuningTrial) -> "TuningTrialResponse":
        return cls(
            id=trial.id,
            study_id=trial.study_id,
            trial_number=trial.trial_number,
            params=trial.params,
            value=trial.value,
            state=trial.state,
            started_at=trial.started_at,
            completed_at=trial.completed_at,
            created_at=trial.created_at,
        )


class BestParamsResponse(BaseModel):
    """最优超参数响应。"""

    study_id: uuid.UUID
    trial_id: uuid.UUID | None
    trial_number: int | None
    value: float | None
    params: dict[str, Any]


class TuningVisualizationResponse(BaseModel):
    """调优可视化数据。"""

    optimization_history: list[dict[str, Any]]
    param_importances: dict[str, float]
