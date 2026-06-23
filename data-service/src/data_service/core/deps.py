"""Data service dependencies."""

from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from data_service.core.config import get_settings
from platform_common.auth.jwt import JWTManager
from platform_common.constants.error_codes import ErrorCode
from platform_common.db.session import DatabaseManager
from platform_common.exceptions.base import UnauthorizedError
from platform_common.schemas.common import TokenPayload

_settings = get_settings()
db_manager = DatabaseManager(_settings.database_url, echo=_settings.debug)
jwt_manager = JWTManager(_settings)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Provide database session."""
    async for session in db_manager.get_session():
        yield session


async def get_current_user_payload(
    authorization: Annotated[str | None, Header()] = None,
) -> TokenPayload:
    """Validate JWT from Authorization header."""
    if not authorization or not authorization.startswith("Bearer "):
        raise UnauthorizedError(
            message="Missing or invalid authorization header",
            code=ErrorCode.UNAUTHORIZED,
        )
    token = authorization.removeprefix("Bearer ").strip()
    return jwt_manager.decode_token(token, expected_type="access")


def get_trace_id(request: Request) -> str:
    """Get trace ID from request state."""
    return getattr(request.state, "trace_id", "")
