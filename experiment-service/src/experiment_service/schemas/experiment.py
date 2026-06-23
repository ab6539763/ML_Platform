"""实验跟踪 Pydantic 模型。"""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from experiment_service.models import Experiment, ExperimentRun


class ExperimentCreate(BaseModel):
    """创建实验请求。"""

    name: str = Field(min_length=1, max_length=256, description="实验名称")
    description: str | None = Field(default=None, description="实验描述")
    tags: dict[str, Any] = Field(default_factory=dict, description="标签")


class ExperimentResponse(BaseModel):
    """实验响应。"""

    id: uuid.UUID
    name: str
    description: str | None
    mlflow_experiment_id: str | None
    tags: dict[str, Any]
    created_by: uuid.UUID
    created_at: datetime

    model_config = {"from_attributes": True}


class ExperimentRunCreate(BaseModel):
    """创建实验运行请求。"""

    name: str | None = Field(default=None, description="运行名称")
    params: dict[str, Any] = Field(default_factory=dict, description="超参数")
    tags: dict[str, Any] = Field(default_factory=dict, description="标签")
    training_job_id: uuid.UUID | None = Field(default=None, description="关联训练任务 ID")


class ExperimentRunFinish(BaseModel):
    """结束实验运行请求。"""

    status: str = Field(default="finished", description="状态：finished | failed | killed")


class ExperimentRunResponse(BaseModel):
    """实验运行响应。"""

    id: uuid.UUID
    experiment_id: uuid.UUID
    name: str | None
    mlflow_run_id: str | None
    training_job_id: uuid.UUID | None
    status: str
    params: dict[str, Any]
    tags: dict[str, Any]
    artifact_uri: str | None
    started_at: datetime
    ended_at: datetime | None

    model_config = {"from_attributes": True}


class MetricLogRequest(BaseModel):
    """记录指标请求。"""

    key: str = Field(description="指标名称")
    value: float = Field(description="指标值")
    step: int = Field(default=0, description="步数/轮次")


class MetricPointResponse(BaseModel):
    """指标点响应。"""

    key: str
    value: float
    step: int
    recorded_at: datetime

    model_config = {"from_attributes": True}


class ExperimentCompareRequest(BaseModel):
    """多实验/运行对比请求。"""

    run_ids: list[uuid.UUID] = Field(min_length=2, description="待对比的运行 ID 列表")
    metrics: list[str] | None = Field(default=None, description="指定对比指标，默认全部")


class ExperimentCompareResponse(BaseModel):
    """实验对比结果。"""

    runs: list[ExperimentRunResponse]
    metric_table: dict[str, dict[str, float | None]]
