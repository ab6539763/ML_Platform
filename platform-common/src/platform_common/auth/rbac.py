"""Role-based access control helpers."""

from platform_common.exceptions.base import ForbiddenError


def has_permission(user_permissions: list[str], required: str) -> bool:
    """Check if user has the required permission."""
    if "*" in user_permissions:
        return True
    if required in user_permissions:
        return True
    resource = required.split(":")[0] if ":" in required else required
    return f"{resource}:*" in user_permissions


def require_permission(user_permissions: list[str], required: str) -> None:
    """Raise ForbiddenError if permission is missing."""
    if not has_permission(user_permissions, required):
        raise ForbiddenError(message=f"Missing permission: {required}")


def require_any_permission(user_permissions: list[str], required: list[str]) -> None:
    """Raise ForbiddenError if none of the permissions match."""
    if not any(has_permission(user_permissions, perm) for perm in required):
        raise ForbiddenError(message=f"Missing one of permissions: {', '.join(required)}")
