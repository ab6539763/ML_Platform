"""Admin service configuration."""

from functools import lru_cache

from pydantic import Field

from platform_common.config.settings import BaseAppSettings


class AdminSettings(BaseAppSettings):
    """Admin service settings."""

    app_name: str = "admin-service"
    host: str = "0.0.0.0"
    port: int = 8009
    db_schema: str = "admin"


@lru_cache
def get_settings() -> AdminSettings:
    """Return cached settings instance."""
    return AdminSettings()
