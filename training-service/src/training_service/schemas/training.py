"""训练任务 Pydantic 模型。"""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field

from training_service.models import TrainingJob


class TrainingJobCreate(BaseModel):
    """创建训练任务请求。"""

    name: str = Field(min_length=1, max_length=256, description="任务名称")
    algorithm_name: str = Field(description="算法名称，如 random_forest_classifier")
    dataset_version_id: uuid.UUID = Field(description="数据集版本 ID")
    target_column: str = Field(description="目标列名")
    hyperparameters: dict[str, Any] = Field(default_factory=dict, description="超参数")
    feature_columns: list[str] | None = Field(default=None, description="特征列，默认自动推断")
    feature_pipeline_id: uuid.UUID | None = Field(default=None, description="特征流水线 ID")
    resource_config: dict[str, Any] = Field(
        default_factory=lambda: {"cpu_cores": 2, "memory_gb": 4, "gpu_count": 0},
        description="资源配置",
    )
    idempotency_key: str | None = Field(default=None, description="幂等键，防止重复提交")
    resume_checkpoint_id: uuid.UUID | None = Field(default=None, description="续训检查点 ID")


class TrainingJobResponse(BaseModel):
    """训练任务响应。"""

    id: uuid.UUID
    name: str
    algorithm_name: str
    algorithm_display_name: str
    dataset_version_id: uuid.UUID
    target_column: str
    hyperparameters: dict[str, Any]
    resource_config: dict[str, Any]
    status: str
    progress: Decimal
    current_epoch: int
    total_epochs: int | None
    error_message: str | None
    output_model_path: str | None
    final_metrics: dict[str, Any] | None
    celery_task_id: str | None
    created_by: uuid.UUID
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime

    @classmethod
    def from_job(cls, job: TrainingJob) -> "TrainingJobResponse":
        """从 ORM 对象构建响应，填充算法展示字段。"""
        return cls(
            id=job.id,
            name=job.name,
            algorithm_name=job.algorithm.name,
            algorithm_display_name=job.algorithm.display_name,
            dataset_version_id=job.dataset_version_id,
            target_column=job.target_column,
            hyperparameters=job.hyperparameters,
            resource_config=job.resource_config,
            status=job.status,
            progress=job.progress,
            current_epoch=job.current_epoch,
            total_epochs=job.total_epochs,
            error_message=job.error_message,
            output_model_path=job.output_model_path,
            final_metrics=job.final_metrics,
            celery_task_id=job.celery_task_id,
            created_by=job.created_by,
            started_at=job.started_at,
            completed_at=job.completed_at,
            created_at=job.created_at,
        )


class TrainingMetricPoint(BaseModel):
    """单条训练指标。"""

    metric_name: str
    metric_value: float
    epoch: int | None
    step: int | None
    recorded_at: datetime

    model_config = {"from_attributes": True}


class AlgorithmResponse(BaseModel):
    """算法元信息响应。"""

    id: uuid.UUID
    name: str
    display_name: str
    category: str
    framework: str
    description: str | None
    parameter_schema: dict[str, Any]

    model_config = {"from_attributes": True}


class CheckpointResponse(BaseModel):
    """检查点响应。"""

    id: uuid.UUID
    epoch: int
    storage_path: str
    is_best: bool
    metrics_snapshot: dict[str, Any] | None
    created_at: datetime

    model_config = {"from_attributes": True}
