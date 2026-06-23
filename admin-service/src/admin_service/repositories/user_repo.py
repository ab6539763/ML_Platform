"""User data access layer."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from admin_service.models import Role, User
from platform_common.exceptions.base import NotFoundError
from platform_common.constants.error_codes import ErrorCode


class UserRepository:
    """Repository for user CRUD operations."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        """Get user by ID with roles and permissions."""
        stmt = (
            select(User)
            .options(selectinload(User.roles).selectinload(Role.permissions))
            .where(User.id == user_id, User.deleted_at.is_(None))
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> User | None:
        """Get user by username."""
        stmt = (
            select(User)
            .options(selectinload(User.roles).selectinload(Role.permissions))
            .where(User.username == username, User.deleted_at.is_(None))
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_users(self, page: int, page_size: int) -> tuple[list[User], int]:
        """List users with pagination."""
        count_stmt = select(func.count()).select_from(User).where(User.deleted_at.is_(None))
        total = (await self._session.execute(count_stmt)).scalar_one()

        stmt = (
            select(User)
            .options(selectinload(User.roles).selectinload(Role.permissions))
            .where(User.deleted_at.is_(None))
            .order_by(User.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def create(self, user: User) -> User:
        """Persist a new user."""
        self._session.add(user)
        await self._session.flush()
        await self._session.refresh(user, attribute_names=["roles"])
        return user

    async def get_roles_by_names(self, names: list[str]) -> list[Role]:
        """Fetch roles by name list."""
        stmt = select(Role).where(Role.name.in_(names))
        result = await self._session.execute(stmt)
        roles = list(result.scalars().all())
        if len(roles) != len(set(names)):
            found = {r.name for r in roles}
            missing = set(names) - found
            raise NotFoundError(
                message=f"Roles not found: {', '.join(missing)}",
                code=ErrorCode.ROLE_NOT_FOUND,
            )
        return roles

    async def soft_delete(self, user: User) -> None:
        """Soft delete a user."""
        from platform_common.utils.helpers import utc_now

        user.deleted_at = utc_now()
        user.is_active = False
