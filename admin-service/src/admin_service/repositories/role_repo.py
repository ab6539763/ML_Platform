"""Role data access layer."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from admin_service.models import Role


class RoleRepository:
    """Repository for role queries."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_roles(self) -> list[Role]:
        """List all roles with permissions."""
        stmt = select(Role).options(selectinload(Role.permissions)).order_by(Role.name)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
