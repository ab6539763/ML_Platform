"""Authentication business logic."""

import uuid
from datetime import UTC, datetime

import redis.asyncio as aioredis
from sqlalchemy.ext.asyncio import AsyncSession

from admin_service.core.config import AdminSettings
from admin_service.core.deps import jwt_manager
from admin_service.models import User
from admin_service.repositories.user_repo import UserRepository
from admin_service.schemas.auth import LoginRequest, TokenResponse
from platform_common.auth.password import verify_password
from platform_common.constants.error_codes import ErrorCode
from platform_common.exceptions.base import UnauthorizedError


def collect_permissions(user: User) -> list[str]:
    """Collect all permission codes for a user."""
    if user.is_superuser:
        return ["*"]
    perms: set[str] = set()
    for role in user.roles:
        for perm in role.permissions:
            perms.add(perm.code)
    return sorted(perms)


class AuthService:
    """Handle login, token refresh, and logout."""

    def __init__(self, session: AsyncSession, settings: AdminSettings) -> None:
        self._session = session
        self._settings = settings
        self._users = UserRepository(session)
        self._redis: aioredis.Redis | None = None

    async def _get_redis(self) -> aioredis.Redis:
        if self._redis is None:
            self._redis = aioredis.from_url(self._settings.redis_url, decode_responses=True)
        return self._redis

    async def login(self, request: LoginRequest) -> TokenResponse:
        """Authenticate user and return JWT tokens."""
        user = await self._users.get_by_username(request.username)
        if user is None or not verify_password(request.password, user.password_hash):
            raise UnauthorizedError(
                message="Invalid username or password",
                code=ErrorCode.INVALID_CREDENTIALS,
            )
        if not user.is_active:
            raise UnauthorizedError(message="User account is inactive")

        permissions = collect_permissions(user)
        access_token = jwt_manager.create_access_token(
            user_id=str(user.id),
            username=user.username,
            permissions=permissions,
        )
        refresh_token = jwt_manager.create_refresh_token(
            user_id=str(user.id),
            username=user.username,
        )

        redis = await self._get_redis()
        await redis.setex(
            f"refresh_token:{user.id}",
            self._settings.jwt_refresh_token_expire_days * 86400,
            refresh_token,
        )

        user.last_login_at = datetime.now(UTC)
        await self._session.flush()

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=self._settings.jwt_access_token_expire_minutes * 60,
        )

    async def refresh(self, refresh_token: str) -> TokenResponse:
        """Issue new access token from refresh token."""
        payload = jwt_manager.decode_token(refresh_token, expected_type="refresh")
        redis = await self._get_redis()
        stored = await redis.get(f"refresh_token:{payload.sub}")
        if stored != refresh_token:
            raise UnauthorizedError(message="Refresh token revoked or invalid")

        user = await self._users.get_by_id(uuid.UUID(payload.sub))
        if user is None or not user.is_active:
            raise UnauthorizedError(message="User not found or inactive")

        permissions = collect_permissions(user)
        access_token = jwt_manager.create_access_token(
            user_id=str(user.id),
            username=user.username,
            permissions=permissions,
        )
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=self._settings.jwt_access_token_expire_minutes * 60,
        )

    async def logout(self, user_id: str) -> None:
        """Revoke refresh token."""
        redis = await self._get_redis()
        await redis.delete(f"refresh_token:{user_id}")
