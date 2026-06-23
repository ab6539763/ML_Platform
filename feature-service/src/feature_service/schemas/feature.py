"""Pydantic schemas for feature engineering."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class PipelineStep(BaseModel):
    """Single pipeline step definition."""

    name: str = Field(min_length=1, max_length=64)
    type: str = Field(
        description="standard_scale|min_max_scale|one_hot_encode|label_encode|drop_columns|fill_missing|variance_threshold"
    )
    params: dict[str, Any] = Field(default_factory=dict)


class FeatureSetCreate(BaseModel):
    """Create feature set."""

    name: str = Field(min_length=1, max_length=256)
    description: str | None = None
    entity_key: str | None = None


class FeatureDefinitionCreate(BaseModel):
    """Create feature definition."""

    name: str
    dtype: str = "float"
    description: str | None = None
    transformation: dict[str, Any] | None = None


class FeatureSetResponse(BaseModel):
    """Feature set response."""

    id: uuid.UUID
    name: str
    description: str | None
    entity_key: str | None
    created_by: uuid.UUID
    created_at: datetime
    definitions: list["FeatureDefinitionResponse"] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class FeatureDefinitionResponse(BaseModel):
    """Feature definition response."""

    id: uuid.UUID
    name: str
    dtype: str
    description: str | None
    transformation: dict[str, Any] | None
    created_at: datetime

    model_config = {"from_attributes": True}


class FeaturePipelineCreate(BaseModel):
    """Create feature pipeline."""

    name: str = Field(min_length=1, max_length=256)
    feature_set_id: uuid.UUID | None = None
    dataset_version_id: uuid.UUID
    steps: list[PipelineStep]
    version: str = "v1"


class FeaturePipelineResponse(BaseModel):
    """Feature pipeline response."""

    id: uuid.UUID
    name: str
    feature_set_id: uuid.UUID | None
    dataset_version_id: uuid.UUID | None
    steps: list[dict[str, Any]]
    version: str
    status: str
    artifact_path: str | None
    output_columns: list[str] | None
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TransformResponse(BaseModel):
    """Transform output preview."""

    columns: list[str]
    rows: list[dict[str, Any]]
    row_count: int
