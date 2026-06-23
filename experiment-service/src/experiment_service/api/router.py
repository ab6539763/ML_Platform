"""API 路由聚合。"""

from fastapi import APIRouter

from experiment_service.api.v1.experiments import router as experiments_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(experiments_router)
