"""Gateway configuration."""

from functools import lru_cache

from pydantic import Field

from platform_common.config.settings import BaseAppSettings


class GatewaySettings(BaseAppSettings):
    """Gateway service settings."""

    app_name: str = "gateway"
    host: str = "0.0.0.0"
    port: int = 8000

    admin_service_url: str = Field(default="http://localhost:8009")
    data_service_url: str = Field(default="http://localhost:8001")
    feature_service_url: str = Field(default="http://localhost:8002")
    training_service_url: str = Field(default="http://localhost:8003")
    tuning_service_url: str = Field(default="http://localhost:8004")
    experiment_service_url: str = Field(default="http://localhost:8005")
    rate_limit_requests: int = Field(default=100, description="Requests per minute per user")
    rate_limit_window_seconds: int = 60

    public_paths: list[str] = Field(
        default_factory=lambda: [
            "/health",
            "/docs",
            "/openapi.json",
            "/redoc",
            "/api/v1/auth/login",
            "/api/v1/auth/refresh",
        ]
    )


@lru_cache
def get_settings() -> GatewaySettings:
    """Return cached settings."""
    return GatewaySettings()
