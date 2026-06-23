"""Pydantic schemas for dataset management."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field


class DatasetCreate(BaseModel):
    """Create dataset request."""

    name: str = Field(min_length=1, max_length=256)
    description: str | None = None
    format: str = Field(pattern="^(csv|parquet|json|image_folder)$")
    tags: list[str] = Field(default_factory=list)


class DatasetUpdate(BaseModel):
    """Update dataset request."""

    name: str | None = Field(default=None, min_length=1, max_length=256)
    description: str | None = None
    tags: list[str] | None = None


class DatasetVersionResponse(BaseModel):
    """Dataset version response."""

    id: uuid.UUID
    dataset_id: uuid.UUID
    version: str
    storage_path: str
    file_size_bytes: int
    row_count: int | None
    column_count: int | None
    schema_json: dict[str, Any] | None
    checksum: str | None
    parent_version_id: uuid.UUID | None
    status: str
    created_by: uuid.UUID
    created_at: datetime

    model_config = {"from_attributes": True}


class DatasetResponse(BaseModel):
    """Dataset response."""

    id: uuid.UUID
    name: str
    description: str | None
    format: str
    tags: list[str]
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime
    latest_version: DatasetVersionResponse | None = None
    version_count: int = 0

    model_config = {"from_attributes": True}


class DatasetStatisticsResponse(BaseModel):
    """Dataset statistics response."""

    id: uuid.UUID
    dataset_version_id: uuid.UUID
    column_stats: dict[str, Any]
    correlation_matrix: dict[str, Any] | None
    summary: dict[str, Any] | None
    computed_at: datetime

    model_config = {"from_attributes": True}


class DataQualityReportResponse(BaseModel):
    """Data quality report response."""

    id: uuid.UUID
    dataset_version_id: uuid.UUID
    overall_score: Decimal | None
    issues: list[dict[str, Any]]
    recommendations: list[str] | None
    created_at: datetime

    model_config = {"from_attributes": True}


class DatasetPreviewResponse(BaseModel):
    """Paginated dataset preview."""

    columns: list[str]
    rows: list[dict[str, Any]]
    total_rows: int
    page: int
    page_size: int
