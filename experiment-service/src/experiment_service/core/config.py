"""实验跟踪服务配置。"""

from functools import lru_cache

from pydantic import Field

from platform_common.config.settings import BaseAppSettings


class ExperimentSettings(BaseAppSettings):
    """实验跟踪服务配置项。"""

    app_name: str = "experiment-service"
    app_version: str = "0.5.0"
    host: str = "0.0.0.0"
    port: int = 8005

    mlflow_tracking_uri: str = Field(
        default="file:///tmp/mlops-mlflow",
        description="MLflow Tracking URI（可选，用于同步）",
    )
    artifact_root: str = Field(default="/tmp/mlops-artifacts", description="实验产物根目录")


@lru_cache
def get_settings() -> ExperimentSettings:
    return ExperimentSettings()
