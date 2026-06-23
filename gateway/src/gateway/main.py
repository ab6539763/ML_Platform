"""API Gateway FastAPI application."""

from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from gateway.core.config import get_settings
from gateway.middleware.auth import AuthMiddleware
from gateway.middleware.rate_limit import RateLimitMiddleware
from gateway.routing.proxy import ServiceRouter
from platform_common.api.response import ApiResponse
from platform_common.logging.setup import setup_logging
from platform_common.middleware.fastapi import (
    RequestLoggingMiddleware,
    TraceIdMiddleware,
    register_exception_handlers,
)
from platform_common.schemas.common import HealthStatus


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gateway lifespan."""
    yield


def create_app() -> FastAPI:
    """Create gateway application."""
    settings = get_settings()
    setup_logging(settings.log_level, settings.app_name)
    router = ServiceRouter(settings)

    app = FastAPI(
        title="MLOps API Gateway",
        version=settings.app_version,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(RateLimitMiddleware, settings=settings)
    app.add_middleware(AuthMiddleware, settings=settings)
    app.add_middleware(TraceIdMiddleware)
    register_exception_handlers(app)

    @app.get("/health", response_model=ApiResponse[HealthStatus], tags=["health"])
    async def health(request: Request) -> ApiResponse[HealthStatus]:
        """Gateway health check with upstream status."""
        trace_id = getattr(request.state, "trace_id", "")
        upstream_status: dict[str, str] = {}

        async with httpx.AsyncClient(timeout=5.0) as client:
            for name, url in [
                ("admin-service", settings.admin_service_url),
                ("data-service", settings.data_service_url),
                ("feature-service", settings.feature_service_url),
            ]:
                try:
                    resp = await client.get(f"{url}/health")
                    upstream_status[name] = "healthy" if resp.status_code == 200 else "unhealthy"
                except httpx.RequestError:
                    upstream_status[name] = "unreachable"

        overall = "healthy" if all(v == "healthy" for v in upstream_status.values()) else "degraded"
        return ApiResponse.success(
            data=HealthStatus(
                status=overall,
                service=settings.app_name,
                version=settings.app_version,
            ),
            trace_id=trace_id,
        )

    @app.api_route(
        "/api/v1/{path:path}",
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        include_in_schema=False,
    )
    async def proxy_api(request: Request):
        """Proxy all /api/v1/* requests to backend services."""
        return await router.proxy(request)

    return app


app = create_app()
