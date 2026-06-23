"""User and role management API routes."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from admin_service.core.deps import get_current_user_payload, get_db, get_trace_id
from admin_service.repositories.role_repo import RoleRepository
from admin_service.schemas.user import RoleResponse, UserCreate, UserResponse, UserUpdate
from admin_service.services.auth_service import collect_permissions
from admin_service.services.user_service import UserService
from platform_common.api.response import ApiResponse, PagedResponse
from platform_common.auth.rbac import require_permission
from platform_common.schemas.common import PaginationParams, TokenPayload

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=ApiResponse[PagedResponse[UserResponse]])
async def list_users(
    request: Request,
    pagination: Annotated[PaginationParams, Depends()],
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[PagedResponse[UserResponse]]:
    """List users with pagination."""
    service = UserService(session)
    data = await service.list_users(
        pagination.page,
        pagination.page_size,
        payload.permissions,
    )
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.post("/users", response_model=ApiResponse[UserResponse])
async def create_user(
    body: UserCreate,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[UserResponse]:
    """Create a new user."""
    service = UserService(session)
    user = await service.create_user(body, payload.permissions)
    return ApiResponse.success(data=user, trace_id=get_trace_id(request))


@router.get("/users/{user_id}", response_model=ApiResponse[UserResponse])
async def get_user(
    user_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[UserResponse]:
    """Get user by ID."""
    service = UserService(session)
    user = await service.get_user(user_id, payload.permissions)
    return ApiResponse.success(data=user, trace_id=get_trace_id(request))


@router.put("/users/{user_id}", response_model=ApiResponse[UserResponse])
async def update_user(
    user_id: uuid.UUID,
    body: UserUpdate,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[UserResponse]:
    """Update user."""
    service = UserService(session)
    user = await service.update_user(user_id, body, payload.permissions)
    return ApiResponse.success(data=user, trace_id=get_trace_id(request))


@router.delete("/users/{user_id}", response_model=ApiResponse[None])
async def delete_user(
    user_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[None]:
    """Soft delete user."""
    service = UserService(session)
    await service.delete_user(user_id, payload.permissions)
    return ApiResponse.success(message="User deleted", trace_id=get_trace_id(request))


@router.get("/roles", response_model=ApiResponse[list[RoleResponse]])
async def list_roles(
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[list[RoleResponse]]:
    """List all roles."""
    require_permission(payload.permissions, "admin:read")
    repo = RoleRepository(session)
    roles = await repo.list_roles()
    data = [
        RoleResponse(
            id=r.id,
            name=r.name,
            description=r.description,
            is_system=r.is_system,
            permissions=[p.code for p in r.permissions],
        )
        for r in roles
    ]
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))
