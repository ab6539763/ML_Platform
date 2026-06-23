"""训练服务配置。"""

from functools import lru_cache

from pydantic import Field

from platform_common.config.settings import BaseAppSettings


class TrainingSettings(BaseAppSettings):
    """训练服务配置项。"""

    app_name: str = "training-service"
    app_version: str = "0.4.0"
    host: str = "0.0.0.0"
    port: int = 8003

    data_service_url: str = Field(default="http://localhost:8001")
    celery_broker_url: str = Field(default="redis://localhost:6379/1")
    celery_result_backend: str = Field(default="redis://localhost:6379/2")

    minio_endpoint: str = Field(default="localhost:9000")
    minio_access_key: str = Field(default="minioadmin")
    minio_secret_key: str = Field(default="minioadmin")
    minio_bucket: str = Field(default="mlops-models")
    minio_dataset_bucket: str = Field(default="mlops-datasets")
    minio_secure: bool = False


@lru_cache
def get_settings() -> TrainingSettings:
    return TrainingSettings()
