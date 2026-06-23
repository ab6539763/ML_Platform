"""Unified API response models."""

from datetime import UTC, datetime
from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """Standard API response wrapper."""

    code: int = Field(default=0, description="Business error code, 0 means success")
    message: str = Field(default="success", description="Human-readable message")
    data: T | None = Field(default=None, description="Response payload")
    trace_id: str = Field(default="", description="Request trace identifier")
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Response timestamp in UTC",
    )

    @classmethod
    def success(
        cls,
        data: T | None = None,
        message: str = "success",
        trace_id: str = "",
    ) -> "ApiResponse[T]":
        """Create a successful response."""
        return cls(code=0, message=message, data=data, trace_id=trace_id)

    @classmethod
    def error(
        cls,
        code: int,
        message: str,
        trace_id: str = "",
        data: T | None = None,
    ) -> "ApiResponse[T]":
        """Create an error response."""
        return cls(code=code, message=message, data=data, trace_id=trace_id)


class PageMeta(BaseModel):
    """Pagination metadata."""

    page: int = Field(ge=1, description="Current page number")
    page_size: int = Field(ge=1, le=200, description="Items per page")
    total: int = Field(ge=0, description="Total item count")
    total_pages: int = Field(ge=0, description="Total page count")


class PagedResponse(BaseModel, Generic[T]):
    """Paginated list response."""

    items: list[T] = Field(default_factory=list)
    meta: PageMeta
