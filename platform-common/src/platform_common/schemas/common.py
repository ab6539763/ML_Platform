"""Shared Pydantic schemas."""

from pydantic import BaseModel, Field


class PaginationParams(BaseModel):
    """Common pagination query parameters."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=200)


class HealthStatus(BaseModel):
    """Service health check response."""

    status: str = "healthy"
    service: str = ""
    version: str = "0.2.0"


class TokenPayload(BaseModel):
    """Decoded JWT token payload."""

    sub: str
    username: str
    permissions: list[str] = Field(default_factory=list)
    exp: int | None = None
    type: str = "access"
