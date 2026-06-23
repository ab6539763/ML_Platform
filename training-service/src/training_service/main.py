"""训练服务 FastAPI 应用入口。"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from platform_common.api.response import ApiResponse
from platform_common.logging.setup import setup_logging
from platform_common.middleware.fastapi import (
    RequestLoggingMiddleware,
    TraceIdMiddleware,
    register_exception_handlers,
)
from platform_common.schemas.common import HealthStatus
from training_service.api.router import api_router
from training_service.core.config import get_settings
from training_service.core.deps import db_manager
from training_service.services.algorithm_sync import sync_algorithms


@asynccontextmanager
async def lifespan(app: FastAPI):
    async for session in db_manager.get_session():
        await sync_algorithms(session)
        break
    yield
    await db_manager.dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    setup_logging(settings.log_level, settings.app_name)

    app = FastAPI(
        title="MLOps 训练服务",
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
    app.add_middleware(TraceIdMiddleware)
    register_exception_handlers(app)

    @app.get("/health", response_model=ApiResponse[HealthStatus], tags=["健康检查"])
    async def health() -> ApiResponse[HealthStatus]:
        return ApiResponse.success(
            data=HealthStatus(
                status="healthy",
                service=settings.app_name,
                version=settings.app_version,
            )
        )

    app.include_router(api_router)
    return app


app = create_app()
