"""API router aggregation."""

from fastapi import APIRouter

from data_service.api.v1.datasets import router as datasets_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(datasets_router)
