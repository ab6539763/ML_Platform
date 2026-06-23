"""Feature engineering API routes."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from feature_service.core.deps import get_current_user_payload, get_db, get_trace_id, get_user_id
from feature_service.schemas.feature import (
    FeatureDefinitionCreate,
    FeatureDefinitionResponse,
    FeaturePipelineCreate,
    FeaturePipelineResponse,
    FeatureSetCreate,
    FeatureSetResponse,
    TransformResponse,
)
from feature_service.services.feature_service import FeatureService
from feature_service.services.storage import get_pipeline_storage
from platform_common.api.response import ApiResponse, PagedResponse
from platform_common.schemas.common import PaginationParams, TokenPayload

router = APIRouter(tags=["features"])


def _auth_token(authorization: Annotated[str | None, Header()] = None) -> str:
    return (authorization or "").removeprefix("Bearer ").strip()


def _service(session: AsyncSession) -> FeatureService:
    return FeatureService(session, get_pipeline_storage())


@router.post("/feature-sets", response_model=ApiResponse[FeatureSetResponse])
async def create_feature_set(
    body: FeatureSetCreate,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[FeatureSetResponse]:
    data = await _service(session).create_feature_set(body, get_user_id(payload), payload.permissions)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.get("/feature-sets", response_model=ApiResponse[PagedResponse[FeatureSetResponse]])
async def list_feature_sets(
    request: Request,
    pagination: Annotated[PaginationParams, Depends()],
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[PagedResponse[FeatureSetResponse]]:
    data = await _service(session).list_feature_sets(
        pagination.page, pagination.page_size, payload.permissions
    )
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.post(
    "/feature-sets/{feature_set_id}/definitions",
    response_model=ApiResponse[FeatureDefinitionResponse],
)
async def add_definition(
    feature_set_id: uuid.UUID,
    body: FeatureDefinitionCreate,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[FeatureDefinitionResponse]:
    data = await _service(session).add_definition(feature_set_id, body, payload.permissions)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.post("/feature-pipelines", response_model=ApiResponse[FeaturePipelineResponse])
async def create_pipeline(
    body: FeaturePipelineCreate,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
    token: Annotated[str, Depends(_auth_token)],
) -> ApiResponse[FeaturePipelineResponse]:
    data = await _service(session).create_pipeline(
        body, get_user_id(payload), payload.permissions, token
    )
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.get("/feature-pipelines", response_model=ApiResponse[PagedResponse[FeaturePipelineResponse]])
async def list_pipelines(
    request: Request,
    pagination: Annotated[PaginationParams, Depends()],
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[PagedResponse[FeaturePipelineResponse]]:
    data = await _service(session).list_pipelines(
        pagination.page, pagination.page_size, payload.permissions
    )
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.get("/feature-pipelines/{pipeline_id}", response_model=ApiResponse[FeaturePipelineResponse])
async def get_pipeline(
    pipeline_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[FeaturePipelineResponse]:
    data = await _service(session).get_pipeline(pipeline_id, payload.permissions)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.post("/feature-pipelines/{pipeline_id}/fit", response_model=ApiResponse[FeaturePipelineResponse])
async def fit_pipeline(
    pipeline_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
    token: Annotated[str, Depends(_auth_token)],
) -> ApiResponse[FeaturePipelineResponse]:
    data = await _service(session).fit_pipeline(pipeline_id, payload.permissions, token)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.post("/feature-pipelines/{pipeline_id}/transform", response_model=ApiResponse[TransformResponse])
async def transform_pipeline(
    pipeline_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
    token: Annotated[str, Depends(_auth_token)],
) -> ApiResponse[TransformResponse]:
    data = await _service(session).transform_pipeline(pipeline_id, payload.permissions, token)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))
