"""Dataset business logic."""

import uuid
from typing import Any

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import attributes

from data_service.models import DataQualityReport, Dataset, DatasetStatistics, DatasetVersion
from data_service.repositories.dataset_repo import DatasetRepository
from data_service.schemas.dataset import (
    DataQualityReportResponse,
    DatasetCreate,
    DatasetPreviewResponse,
    DatasetResponse,
    DatasetStatisticsResponse,
    DatasetUpdate,
    DatasetVersionResponse,
)
from data_service.services.parser import (
    compute_checksum,
    content_type_for_format,
    detect_format,
    load_dataframe,
    schema_from_dataframe,
)
from data_service.services.quality import assess_quality
from data_service.services.statistics import (
    compute_column_stats,
    compute_correlation_matrix,
    compute_summary,
)
from data_service.services.storage import StorageClient
from platform_common.api.response import PageMeta, PagedResponse
from platform_common.auth.rbac import require_permission
from platform_common.constants.error_codes import ErrorCode
from platform_common.exceptions.base import ConflictError, NotFoundError, ValidationError
from platform_common.utils.helpers import calc_total_pages


def _to_version_response(v: DatasetVersion) -> DatasetVersionResponse:
    return DatasetVersionResponse(
        id=v.id,
        dataset_id=v.dataset_id,
        version=v.version,
        storage_path=v.storage_path,
        file_size_bytes=v.file_size_bytes,
        row_count=v.row_count,
        column_count=v.column_count,
        schema_json=v.schema_json,
        checksum=v.checksum,
        parent_version_id=v.parent_version_id,
        status=v.status,
        created_by=v.created_by,
        created_at=v.created_at,
    )


def _to_dataset_response(dataset: Dataset) -> DatasetResponse:
    state = attributes.instance_state(dataset)
    if "versions" in state.unloaded:
        versions: list[DatasetVersion] = []
    else:
        versions = sorted(dataset.versions, key=lambda x: x.created_at, reverse=True)
    latest = _to_version_response(versions[0]) if versions else None
    return DatasetResponse(
        id=dataset.id,
        name=dataset.name,
        description=dataset.description,
        format=dataset.format,
        tags=dataset.tags or [],
        created_by=dataset.created_by,
        created_at=dataset.created_at,
        updated_at=dataset.updated_at,
        latest_version=latest,
        version_count=len(versions),
    )


class DatasetService:
    """Dataset management service."""

    def __init__(self, session: AsyncSession, storage: StorageClient) -> None:
        self._session = session
        self._storage = storage
        self._repo = DatasetRepository(session)

    async def list_datasets(
        self, page: int, page_size: int, permissions: list[str]
    ) -> PagedResponse[DatasetResponse]:
        require_permission(permissions, "dataset:read")
        datasets, total = await self._repo.list_datasets(page, page_size)
        return PagedResponse(
            items=[_to_dataset_response(d) for d in datasets],
            meta=PageMeta(
                page=page,
                page_size=page_size,
                total=total,
                total_pages=calc_total_pages(total, page_size),
            ),
        )

    async def get_dataset(self, dataset_id: uuid.UUID, permissions: list[str]) -> DatasetResponse:
        require_permission(permissions, "dataset:read")
        dataset = await self._repo.require_dataset(dataset_id)
        return _to_dataset_response(dataset)

    async def create_dataset(
        self, data: DatasetCreate, user_id: uuid.UUID, permissions: list[str]
    ) -> DatasetResponse:
        require_permission(permissions, "dataset:write")
        existing = await self._repo.get_by_name(data.name)
        if existing:
            raise ConflictError(message="Dataset name already exists", code=ErrorCode.CONFLICT)
        dataset = Dataset(
            name=data.name,
            description=data.description,
            format=data.format,
            tags=data.tags,
            created_by=user_id,
        )
        created = await self._repo.create(dataset)
        reloaded = await self._repo.get_by_id(created.id)
        assert reloaded is not None
        return _to_dataset_response(reloaded)

    async def update_dataset(
        self, dataset_id: uuid.UUID, data: DatasetUpdate, permissions: list[str]
    ) -> DatasetResponse:
        require_permission(permissions, "dataset:write")
        dataset = await self._repo.require_dataset(dataset_id)
        if data.name is not None:
            dataset.name = data.name
        if data.description is not None:
            dataset.description = data.description
        if data.tags is not None:
            dataset.tags = data.tags
        await self._session.flush()
        return _to_dataset_response(dataset)

    async def delete_dataset(self, dataset_id: uuid.UUID, permissions: list[str]) -> None:
        require_permission(permissions, "dataset:write")
        dataset = await self._repo.require_dataset(dataset_id)
        await self._repo.soft_delete(dataset)

    async def upload_version(
        self,
        dataset_id: uuid.UUID,
        file: UploadFile,
        user_id: uuid.UUID,
        permissions: list[str],
        version_label: str | None = None,
        parent_version_id: uuid.UUID | None = None,
    ) -> DatasetVersionResponse:
        require_permission(permissions, "dataset:write")
        dataset = await self._repo.require_dataset(dataset_id)

        content = await file.read()
        if not content:
            raise ValidationError(message="Uploaded file is empty")

        fmt = detect_format(file.filename or "data.csv", dataset.format)
        checksum = compute_checksum(content)

        versions = await self._repo.list_versions(dataset_id)
        version_num = version_label or f"v{len(versions) + 1}"

        existing = await self._repo.get_version_by_dataset(dataset_id, version_num)
        if existing:
            raise ConflictError(message=f"Version {version_num} already exists")

        object_name = f"datasets/{dataset_id}/{version_num}/{file.filename or 'data'}"
        storage_path = self._storage.upload_bytes(
            object_name, content, content_type_for_format(fmt)
        )

        version = DatasetVersion(
            dataset_id=dataset_id,
            version=version_num,
            storage_path=storage_path,
            file_size_bytes=len(content),
            checksum=checksum,
            parent_version_id=parent_version_id,
            status="processing",
            created_by=user_id,
        )
        await self._repo.create_version(version)

        try:
            df = load_dataframe(content, fmt)
            version.row_count = len(df)
            version.column_count = len(df.columns)
            version.schema_json = schema_from_dataframe(df)
            version.status = "ready"

            stats = DatasetStatistics(
                dataset_version_id=version.id,
                column_stats=compute_column_stats(df),
                correlation_matrix=compute_correlation_matrix(df),
                summary=compute_summary(df),
            )
            await self._repo.save_statistics(stats)

            score, issues, recommendations = assess_quality(df)
            report = DataQualityReport(
                dataset_version_id=version.id,
                overall_score=score,
                issues=issues,
                recommendations=recommendations,
            )
            await self._repo.save_quality_report(report)
        except Exception as exc:
            version.status = "failed"
            raise ValidationError(message=f"Failed to process dataset: {exc}") from exc

        await self._session.flush()
        return _to_version_response(version)

    async def list_versions(
        self, dataset_id: uuid.UUID, permissions: list[str]
    ) -> list[DatasetVersionResponse]:
        require_permission(permissions, "dataset:read")
        await self._repo.require_dataset(dataset_id)
        versions = await self._repo.list_versions(dataset_id)
        return [_to_version_response(v) for v in versions]

    async def get_version(
        self, version_id: uuid.UUID, permissions: list[str]
    ) -> DatasetVersionResponse:
        require_permission(permissions, "dataset:read")
        version = await self._repo.require_version(version_id)
        return _to_version_response(version)

    async def get_statistics(
        self, version_id: uuid.UUID, permissions: list[str]
    ) -> DatasetStatisticsResponse:
        require_permission(permissions, "dataset:read")
        version = await self._repo.require_version(version_id)
        if version.statistics is None:
            raise NotFoundError(message="Statistics not computed yet")
        return DatasetStatisticsResponse.model_validate(version.statistics)

    async def get_quality_report(
        self, version_id: uuid.UUID, permissions: list[str]
    ) -> DataQualityReportResponse:
        require_permission(permissions, "dataset:read")
        version = await self._repo.require_version(version_id)
        if version.quality_report is None:
            raise NotFoundError(message="Quality report not available")
        return DataQualityReportResponse.model_validate(version.quality_report)

    async def preview(
        self,
        version_id: uuid.UUID,
        page: int,
        page_size: int,
        permissions: list[str],
    ) -> DatasetPreviewResponse:
        require_permission(permissions, "dataset:read")
        version = await self._repo.require_version(version_id)
        if version.status != "ready":
            raise ValidationError(message="Dataset version is not ready")

        object_name = version.storage_path.split("/", 1)[1]
        content = self._storage.download_bytes(object_name)
        dataset = await self._repo.require_dataset(version.dataset_id)
        df = load_dataframe(content, dataset.format)

        start = (page - 1) * page_size
        end = start + page_size
        slice_df = df.iloc[start:end]
        rows: list[dict[str, Any]] = slice_df.replace({float("nan"): None}).to_dict(orient="records")

        return DatasetPreviewResponse(
            columns=[str(c) for c in df.columns],
            rows=rows,
            total_rows=len(df),
            page=page,
            page_size=page_size,
        )

    def download_file_bytes(self, version: DatasetVersion) -> bytes:
        """Download raw file bytes for a version."""
        object_name = version.storage_path.split("/", 1)[1]
        return self._storage.download_bytes(object_name)
