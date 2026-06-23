"""API router aggregation."""

from fastapi import APIRouter

from admin_service.api.v1.auth import router as auth_router
from admin_service.api.v1.users import router as users_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth_router)
api_router.include_router(users_router)
