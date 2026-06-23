"""Feature engineering business logic."""

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from feature_service.services.parser import load_dataframe
from feature_service.core.config import FeatureSettings, get_settings
from feature_service.models import FeatureDefinition, FeaturePipeline, FeatureSet
from feature_service.pipelines.builder import (
    build_sklearn_pipeline,
    get_feature_names,
    pipeline_to_dataframe,
)
from feature_service.repositories.feature_repo import FeatureRepository
from feature_service.schemas.feature import (
    FeatureDefinitionCreate,
    FeatureDefinitionResponse,
    FeaturePipelineCreate,
    FeaturePipelineResponse,
    FeatureSetCreate,
    FeatureSetResponse,
    TransformResponse,
)
from feature_service.services.data_client import DataServiceClient
from feature_service.services.storage import PipelineStorage
from platform_common.api.response import PageMeta, PagedResponse
from platform_common.auth.rbac import require_permission
from platform_common.constants.error_codes import ErrorCode
from platform_common.exceptions.base import ConflictError, NotFoundError, ValidationError
from platform_common.utils.helpers import calc_total_pages


class FeatureService:
    """Feature engineering service."""

    def __init__(
        self,
        session: AsyncSession,
        storage: PipelineStorage,
        settings: FeatureSettings | None = None,
    ) -> None:
        self._session = session
        self._storage = storage
        self._settings = settings or get_settings()
        self._repo = FeatureRepository(session)
        self._data_client = DataServiceClient(self._settings)

    async def create_feature_set(
        self, data: FeatureSetCreate, user_id: uuid.UUID, permissions: list[str]
    ) -> FeatureSetResponse:
        require_permission(permissions, "dataset:write")
        existing = await self._repo.get_feature_set_by_name(data.name)
        if existing:
            raise ConflictError(message="Feature set name already exists")
        fs = FeatureSet(
            name=data.name,
            description=data.description,
            entity_key=data.entity_key,
            created_by=user_id,
        )
        created = await self._repo.create_feature_set(fs)
        return FeatureSetResponse.model_validate(created)

    async def list_feature_sets(
        self, page: int, page_size: int, permissions: list[str]
    ) -> PagedResponse[FeatureSetResponse]:
        require_permission(permissions, "dataset:read")
        items, total = await self._repo.list_feature_sets(page, page_size)
        return PagedResponse(
            items=[FeatureSetResponse.model_validate(i) for i in items],
            meta=PageMeta(
                page=page, page_size=page_size, total=total,
                total_pages=calc_total_pages(total, page_size),
            ),
        )

    async def add_definition(
        self,
        feature_set_id: uuid.UUID,
        data: FeatureDefinitionCreate,
        permissions: list[str],
    ) -> FeatureDefinitionResponse:
        require_permission(permissions, "dataset:write")
        fs = await self._repo.require_feature_set(feature_set_id)
        defn = FeatureDefinition(
            feature_set_id=fs.id,
            name=data.name,
            dtype=data.dtype,
            description=data.description,
            transformation=data.transformation,
        )
        created = await self._repo.create_definition(defn)
        return FeatureDefinitionResponse.model_validate(created)

    async def create_pipeline(
        self,
        data: FeaturePipelineCreate,
        user_id: uuid.UUID,
        permissions: list[str],
        token: str,
    ) -> FeaturePipelineResponse:
        require_permission(permissions, "dataset:write")
        version = await self._data_client.get_version(data.dataset_version_id, token)
        if version.get("status") != "ready":
            raise ValidationError(message="Dataset version is not ready")

        pipeline = FeaturePipeline(
            name=data.name,
            feature_set_id=data.feature_set_id,
            dataset_version_id=data.dataset_version_id,
            steps=[s.model_dump() for s in data.steps],
            version=data.version,
            status="draft",
            created_by=user_id,
        )
        created = await self._repo.create_pipeline(pipeline)
        return FeaturePipelineResponse.model_validate(created)

    async def list_pipelines(
        self, page: int, page_size: int, permissions: list[str]
    ) -> PagedResponse[FeaturePipelineResponse]:
        require_permission(permissions, "dataset:read")
        items, total = await self._repo.list_pipelines(page, page_size)
        return PagedResponse(
            items=[FeaturePipelineResponse.model_validate(i) for i in items],
            meta=PageMeta(
                page=page, page_size=page_size, total=total,
                total_pages=calc_total_pages(total, page_size),
            ),
        )

    async def get_pipeline(
        self, pipeline_id: uuid.UUID, permissions: list[str]
    ) -> FeaturePipelineResponse:
        require_permission(permissions, "dataset:read")
        pipeline = await self._repo.require_pipeline(pipeline_id)
        return FeaturePipelineResponse.model_validate(pipeline)

    async def fit_pipeline(
        self, pipeline_id: uuid.UUID, permissions: list[str], token: str
    ) -> FeaturePipelineResponse:
        require_permission(permissions, "dataset:write")
        pipeline = await self._repo.require_pipeline(pipeline_id)
        if not pipeline.dataset_version_id:
            raise ValidationError(message="Pipeline has no dataset version")

        version = await self._data_client.get_version(pipeline.dataset_version_id, token)
        dataset = await self._data_client.get_dataset(uuid.UUID(str(version["dataset_id"])), token)
        fmt = dataset.get("format", "csv")

        content = self._storage.download_dataset(version["storage_path"])
        df = load_dataframe(content, fmt)

        sklearn_pipeline = build_sklearn_pipeline(pipeline.steps)
        result = sklearn_pipeline.fit_transform(df)
        feature_names = get_feature_names(sklearn_pipeline)
        output_df = pipeline_to_dataframe(result, list(df.columns), feature_names)

        artifact_path = self._storage.save_pipeline(str(pipeline.id), sklearn_pipeline)
        pipeline.artifact_path = artifact_path
        pipeline.status = "fitted"
        pipeline.output_columns = [str(c) for c in output_df.columns]
        await self._session.flush()
        return FeaturePipelineResponse.model_validate(pipeline)

    async def transform_pipeline(
        self,
        pipeline_id: uuid.UUID,
        permissions: list[str],
        token: str,
        limit: int = 20,
    ) -> TransformResponse:
        require_permission(permissions, "dataset:read")
        pipeline = await self._repo.require_pipeline(pipeline_id)
        if pipeline.status != "fitted" or not pipeline.artifact_path:
            raise ValidationError(message="Pipeline must be fitted before transform")

        version = await self._data_client.get_version(pipeline.dataset_version_id, token)
        dataset = await self._data_client.get_dataset(uuid.UUID(str(version["dataset_id"])), token)
        fmt = dataset.get("format", "csv")

        content = self._storage.download_dataset(version["storage_path"])
        df = load_dataframe(content, fmt)

        sklearn_pipeline = self._storage.load_pipeline(pipeline.artifact_path)
        result = sklearn_pipeline.transform(df)
        feature_names = pipeline.output_columns or get_feature_names(sklearn_pipeline)
        output_df = pipeline_to_dataframe(result, list(df.columns), feature_names)

        preview = output_df.head(limit).replace({float("nan"): None})
        rows: list[dict[str, Any]] = [
            {str(k): v for k, v in row.items()} for row in preview.to_dict(orient="records")
        ]
        return TransformResponse(
            columns=[str(c) for c in output_df.columns],
            rows=rows,
            row_count=len(output_df),
        )
