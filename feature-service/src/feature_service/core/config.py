"""Feature service configuration."""

from functools import lru_cache

from pydantic import Field

from platform_common.config.settings import BaseAppSettings


class FeatureSettings(BaseAppSettings):
    """Feature service settings."""

    app_name: str = "feature-service"
    app_version: str = "0.3.0"
    host: str = "0.0.0.0"
    port: int = 8002

    minio_endpoint: str = Field(default="localhost:9000")
    minio_access_key: str = Field(default="minioadmin")
    minio_secret_key: str = Field(default="minioadmin")
    minio_bucket: str = Field(default="mlops-datasets")
    minio_pipeline_bucket: str = Field(default="mlops-features")
    minio_secure: bool = False

    data_service_url: str = Field(default="http://localhost:8001")


@lru_cache
def get_settings() -> FeatureSettings:
    return FeatureSettings()
