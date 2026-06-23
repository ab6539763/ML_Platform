"""API 路由聚合。"""

from fastapi import APIRouter

from tuning_service.api.v1.tuning import router as tuning_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(tuning_router)
