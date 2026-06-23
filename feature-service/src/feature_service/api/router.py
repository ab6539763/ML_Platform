"""API router aggregation."""

from fastapi import APIRouter

from feature_service.api.v1.features import router as features_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(features_router)
