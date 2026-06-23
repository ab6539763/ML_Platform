"""训练服务依赖注入。"""

import uuid
from collections.abc import AsyncGenerator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, Header, Request
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from platform_common.auth.jwt import JWTManager
from platform_common.constants.error_codes import ErrorCode
from platform_common.db.session import DatabaseManager
from platform_common.exceptions.base import UnauthorizedError
from platform_common.schemas.common import TokenPayload
from training_service.core.config import get_settings

_settings = get_settings()
db_manager = DatabaseManager(_settings.database_url, echo=_settings.debug)
jwt_manager = JWTManager(_settings)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async for session in db_manager.get_session():
        yield session


async def get_current_user_payload(
    authorization: Annotated[str | None, Header()] = None,
) -> TokenPayload:
    if not authorization or not authorization.startswith("Bearer "):
        raise UnauthorizedError(message="缺少或无效的认证令牌", code=ErrorCode.UNAUTHORIZED)
    token = authorization.removeprefix("Bearer ").strip()
    return jwt_manager.decode_token(token, expected_type="access")


def get_user_id(payload: TokenPayload) -> uuid.UUID:
    return uuid.UUID(payload.sub)


def get_trace_id(request: Request) -> str:
    return getattr(request.state, "trace_id", "")


@lru_cache
def _redis_client() -> Redis:
    return Redis.from_url(_settings.redis_url, decode_responses=True)


async def get_redis() -> Redis:
    return _redis_client()
