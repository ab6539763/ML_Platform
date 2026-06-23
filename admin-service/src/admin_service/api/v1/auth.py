"""Authentication API routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from admin_service.core.config import get_settings
from admin_service.core.deps import get_current_user, get_current_user_payload, get_db, get_trace_id
from admin_service.models import User
from admin_service.schemas.auth import LoginRequest, RefreshRequest, TokenResponse
from admin_service.schemas.user import UserResponse
from admin_service.services.auth_service import AuthService, collect_permissions
from admin_service.services.user_service import to_user_response
from platform_common.api.response import ApiResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=ApiResponse[TokenResponse])
async def login(
    body: LoginRequest,
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[TokenResponse]:
    """Authenticate and return JWT token pair."""
    service = AuthService(session, get_settings())
    tokens = await service.login(body)
    return ApiResponse.success(data=tokens, trace_id=get_trace_id(request))


@router.post("/refresh", response_model=ApiResponse[TokenResponse])
async def refresh_token(
    body: RefreshRequest,
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[TokenResponse]:
    """Refresh access token."""
    service = AuthService(session, get_settings())
    tokens = await service.refresh(body.refresh_token)
    return ApiResponse.success(data=tokens, trace_id=get_trace_id(request))


@router.post("/logout", response_model=ApiResponse[None])
async def logout(
    request: Request,
    payload: Annotated[object, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[None]:
    """Revoke refresh token."""
    from platform_common.schemas.common import TokenPayload

    assert isinstance(payload, TokenPayload)
    service = AuthService(session, get_settings())
    await service.logout(payload.sub)
    return ApiResponse.success(message="Logged out", trace_id=get_trace_id(request))


@router.get("/me", response_model=ApiResponse[UserResponse])
async def get_me(
    request: Request,
    current_user: Annotated[User, Depends(get_current_user)],
) -> ApiResponse[UserResponse]:
    """Get current authenticated user profile."""
    return ApiResponse.success(
        data=to_user_response(current_user),
        trace_id=get_trace_id(request),
    )
