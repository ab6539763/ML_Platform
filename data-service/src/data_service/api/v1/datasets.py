"""Dataset API routes."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from data_service.core.deps import get_current_user_payload, get_db, get_trace_id
from data_service.schemas.dataset import (
    DataQualityReportResponse,
    DatasetCreate,
    DatasetPreviewResponse,
    DatasetResponse,
    DatasetStatisticsResponse,
    DatasetUpdate,
    DatasetVersionResponse,
)
from data_service.services.dataset_service import DatasetService
from data_service.services.storage import get_storage_client
from platform_common.api.response import ApiResponse, PagedResponse
from platform_common.schemas.common import PaginationParams, TokenPayload

router = APIRouter(prefix="/datasets", tags=["datasets"])


def _service(session: AsyncSession) -> DatasetService:
    return DatasetService(session, get_storage_client())


@router.get("", response_model=ApiResponse[PagedResponse[DatasetResponse]])
async def list_datasets(
    request: Request,
    pagination: Annotated[PaginationParams, Depends()],
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[PagedResponse[DatasetResponse]]:
    """List datasets."""
    data = await _service(session).list_datasets(
        pagination.page, pagination.page_size, payload.permissions
    )
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.post("", response_model=ApiResponse[DatasetResponse])
async def create_dataset(
    body: DatasetCreate,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[DatasetResponse]:
    """Create a new dataset."""
    data = await _service(session).create_dataset(
        body, uuid.UUID(payload.sub), payload.permissions
    )
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.get("/{dataset_id}", response_model=ApiResponse[DatasetResponse])
async def get_dataset(
    dataset_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[DatasetResponse]:
    """Get dataset by ID."""
    data = await _service(session).get_dataset(dataset_id, payload.permissions)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.put("/{dataset_id}", response_model=ApiResponse[DatasetResponse])
async def update_dataset(
    dataset_id: uuid.UUID,
    body: DatasetUpdate,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[DatasetResponse]:
    """Update dataset metadata."""
    data = await _service(session).update_dataset(dataset_id, body, payload.permissions)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.delete("/{dataset_id}", response_model=ApiResponse[None])
async def delete_dataset(
    dataset_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[None]:
    """Soft delete dataset."""
    await _service(session).delete_dataset(dataset_id, payload.permissions)
    return ApiResponse.success(message="Dataset deleted", trace_id=get_trace_id(request))


@router.get("/{dataset_id}/versions", response_model=ApiResponse[list[DatasetVersionResponse]])
async def list_versions(
    dataset_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[list[DatasetVersionResponse]]:
    """List dataset versions."""
    data = await _service(session).list_versions(dataset_id, payload.permissions)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.post("/{dataset_id}/versions/upload", response_model=ApiResponse[DatasetVersionResponse])
async def upload_version(
    dataset_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
    file: UploadFile = File(...),
    version: str | None = Form(default=None),
    parent_version_id: uuid.UUID | None = Form(default=None),
) -> ApiResponse[DatasetVersionResponse]:
    """Upload a new dataset version."""
    data = await _service(session).upload_version(
        dataset_id,
        file,
        uuid.UUID(payload.sub),
        payload.permissions,
        version_label=version,
        parent_version_id=parent_version_id,
    )
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.get("/versions/{version_id}", response_model=ApiResponse[DatasetVersionResponse])
async def get_version(
    version_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[DatasetVersionResponse]:
    """Get dataset version by ID."""
    data = await _service(session).get_version(version_id, payload.permissions)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.get(
    "/versions/{version_id}/statistics",
    response_model=ApiResponse[DatasetStatisticsResponse],
)
async def get_statistics(
    version_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[DatasetStatisticsResponse]:
    """Get dataset version statistics."""
    data = await _service(session).get_statistics(version_id, payload.permissions)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.get(
    "/versions/{version_id}/quality-report",
    response_model=ApiResponse[DataQualityReportResponse],
)
async def get_quality_report(
    version_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[DataQualityReportResponse]:
    """Get data quality report."""
    data = await _service(session).get_quality_report(version_id, payload.permissions)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.get(
    "/versions/{version_id}/preview",
    response_model=ApiResponse[DatasetPreviewResponse],
)
async def preview_dataset(
    version_id: uuid.UUID,
    request: Request,
    pagination: Annotated[PaginationParams, Depends()],
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[DatasetPreviewResponse]:
    """Preview dataset rows."""
    data = await _service(session).preview(
        version_id, pagination.page, pagination.page_size, payload.permissions
    )
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))
