"""Pydantic schemas for user management."""

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class UserBase(BaseModel):
    """Shared user fields."""

    username: str = Field(min_length=3, max_length=64)
    email: EmailStr
    full_name: str | None = None


class UserCreate(UserBase):
    """Create user request."""

    password: str = Field(min_length=6, max_length=128)
    role_names: list[str] = Field(default_factory=lambda: ["viewer"])


class UserUpdate(BaseModel):
    """Update user request."""

    email: EmailStr | None = None
    full_name: str | None = None
    is_active: bool | None = None
    role_names: list[str] | None = None


class UserResponse(BaseModel):
    """User response."""

    id: uuid.UUID
    username: str
    email: str
    full_name: str | None
    is_active: bool
    is_superuser: bool
    roles: list[str]
    permissions: list[str]
    last_login_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class RoleResponse(BaseModel):
    """Role response."""

    id: uuid.UUID
    name: str
    description: str | None
    is_system: bool
    permissions: list[str]

    model_config = {"from_attributes": True}
