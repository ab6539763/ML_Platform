"""API 路由聚合。"""

from fastapi import APIRouter

from training_service.api.v1.algorithms import router as algorithms_router
from training_service.api.v1.training import router as training_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(training_router)
api_router.include_router(algorithms_router)
