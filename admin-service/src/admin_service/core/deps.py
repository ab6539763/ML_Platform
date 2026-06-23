"""Application state and dependencies."""

import uuid
from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends, Header, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from admin_service.core.config import get_settings
from admin_service.models import Role, User
from platform_common.auth.jwt import JWTManager
from platform_common.constants.error_codes import ErrorCode
from platform_common.db.session import DatabaseManager
from platform_common.exceptions.base import UnauthorizedError
from platform_common.schemas.common import TokenPayload

_settings = get_settings()
db_manager = DatabaseManager(_settings.database_url, echo=_settings.debug)
jwt_manager = JWTManager(_settings)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Provide database session dependency."""
    async for session in db_manager.get_session():
        yield session


async def get_current_user_payload(
    authorization: Annotated[str | None, Header()] = None,
) -> TokenPayload:
    """Extract and validate JWT from Authorization header."""
    if not authorization or not authorization.startswith("Bearer "):
        raise UnauthorizedError(
            message="Missing or invalid authorization header",
            code=ErrorCode.UNAUTHORIZED,
        )
    token = authorization.removeprefix("Bearer ").strip()
    return jwt_manager.decode_token(token, expected_type="access")


async def get_current_user(
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """Load current user from database."""
    stmt = (
        select(User)
        .options(selectinload(User.roles).selectinload(Role.permissions))
        .where(User.id == uuid.UUID(payload.sub), User.deleted_at.is_(None))
    )
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        raise UnauthorizedError(message="User not found or inactive")
    return user


def get_trace_id(request: Request) -> str:
    """Get trace ID from request state."""
    return getattr(request.state, "trace_id", "")
