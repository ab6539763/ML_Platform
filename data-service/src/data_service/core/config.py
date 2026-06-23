"""Data service configuration."""

from functools import lru_cache

from pydantic import Field

from platform_common.config.settings import BaseAppSettings


class DataSettings(BaseAppSettings):
    """Data service settings."""

    app_name: str = "data-service"
    app_version: str = "0.3.0"
    host: str = "0.0.0.0"
    port: int = 8001

    minio_endpoint: str = Field(default="localhost:9000")
    minio_access_key: str = Field(default="minioadmin")
    minio_secret_key: str = Field(default="minioadmin")
    minio_bucket: str = Field(default="mlops-datasets")
    minio_secure: bool = False


@lru_cache
def get_settings() -> DataSettings:
    """Return cached settings."""
    return DataSettings()
