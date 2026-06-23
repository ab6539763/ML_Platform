"""User management business logic."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from admin_service.models import ResourceQuota, User
from admin_service.repositories.user_repo import UserRepository
from admin_service.schemas.user import UserCreate, UserResponse, UserUpdate
from admin_service.services.auth_service import collect_permissions
from platform_common.api.response import PageMeta, PagedResponse
from platform_common.auth.password import hash_password
from platform_common.auth.rbac import require_permission
from platform_common.constants.error_codes import ErrorCode
from platform_common.exceptions.base import ConflictError, NotFoundError
from platform_common.utils.helpers import calc_total_pages


def to_user_response(user: User) -> UserResponse:
    """Convert ORM user to response schema."""
    return UserResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        is_superuser=user.is_superuser,
        roles=[r.name for r in user.roles],
        permissions=collect_permissions(user),
        last_login_at=user.last_login_at,
        created_at=user.created_at,
    )


class UserService:
    """User CRUD operations."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repo = UserRepository(session)

    async def list_users(
        self,
        page: int,
        page_size: int,
        actor_permissions: list[str],
    ) -> PagedResponse[UserResponse]:
        """List users with RBAC check."""
        require_permission(actor_permissions, "admin:read")
        users, total = await self._repo.list_users(page, page_size)
        return PagedResponse(
            items=[to_user_response(u) for u in users],
            meta=PageMeta(
                page=page,
                page_size=page_size,
                total=total,
                total_pages=calc_total_pages(total, page_size),
            ),
        )

    async def get_user(self, user_id: uuid.UUID, actor_permissions: list[str]) -> UserResponse:
        """Get user by ID."""
        require_permission(actor_permissions, "admin:read")
        user = await self._repo.get_by_id(user_id)
        if user is None:
            raise NotFoundError(
                message="User not found",
                code=ErrorCode.USER_NOT_FOUND,
            )
        return to_user_response(user)

    async def create_user(
        self,
        data: UserCreate,
        actor_permissions: list[str],
    ) -> UserResponse:
        """Create a new user."""
        require_permission(actor_permissions, "admin:write")
        existing = await self._repo.get_by_username(data.username)
        if existing:
            raise ConflictError(
                message="Username already exists",
                code=ErrorCode.USER_ALREADY_EXISTS,
            )

        roles = await self._repo.get_roles_by_names(data.role_names)
        user = User(
            username=data.username,
            email=data.email,
            full_name=data.full_name,
            password_hash=hash_password(data.password),
            roles=roles,
        )
        created = await self._repo.create(user)
        await self._session.flush()
        self._session.add(ResourceQuota(user_id=created.id))
        # reload with relationships
        reloaded = await self._repo.get_by_id(created.id)
        assert reloaded is not None
        return to_user_response(reloaded)

    async def update_user(
        self,
        user_id: uuid.UUID,
        data: UserUpdate,
        actor_permissions: list[str],
    ) -> UserResponse:
        """Update user fields."""
        require_permission(actor_permissions, "admin:write")
        user = await self._repo.get_by_id(user_id)
        if user is None:
            raise NotFoundError(
                message="User not found",
                code=ErrorCode.USER_NOT_FOUND,
            )

        if data.email is not None:
            user.email = data.email
        if data.full_name is not None:
            user.full_name = data.full_name
        if data.is_active is not None:
            user.is_active = data.is_active
        if data.role_names is not None:
            user.roles = await self._repo.get_roles_by_names(data.role_names)

        await self._session.flush()
        reloaded = await self._repo.get_by_id(user_id)
        assert reloaded is not None
        return to_user_response(reloaded)

    async def delete_user(
        self,
        user_id: uuid.UUID,
        actor_permissions: list[str],
    ) -> None:
        """Soft delete a user."""
        require_permission(actor_permissions, "admin:write")
        user = await self._repo.get_by_id(user_id)
        if user is None:
            raise NotFoundError(
                message="User not found",
                code=ErrorCode.USER_NOT_FOUND,
            )
        await self._repo.soft_delete(user)
