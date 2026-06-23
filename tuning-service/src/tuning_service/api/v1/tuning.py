"""超参调优 API。"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from platform_common.api.response import ApiResponse, PagedResponse
from platform_common.schemas.common import PaginationParams, TokenPayload
from tuning_service.core.deps import get_current_user_payload, get_db, get_trace_id, get_user_id
from tuning_service.schemas.tuning import (
    BestParamsResponse,
    TuningStudyCreate,
    TuningStudyResponse,
    TuningTrialResponse,
    TuningVisualizationResponse,
)
from tuning_service.services.tuning_service import TuningService

router = APIRouter(prefix="/tuning", tags=["超参优化"])


def _auth_token(authorization: Annotated[str | None, Header()] = None) -> str:
    return (authorization or "").removeprefix("Bearer ").strip()


def _service(session: AsyncSession) -> TuningService:
    return TuningService(session)


@router.post("/studies", response_model=ApiResponse[TuningStudyResponse], summary="创建调优研究")
async def create_study(
    body: TuningStudyCreate,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
    token: Annotated[str, Depends(_auth_token)],
) -> ApiResponse[TuningStudyResponse]:
    data = await _service(session).create_study(body, get_user_id(payload), payload.permissions, token)
    return ApiResponse.success(data=data, message="调优研究已创建", trace_id=get_trace_id(request))


@router.get("/studies", response_model=ApiResponse[PagedResponse[TuningStudyResponse]], summary="调优研究列表")
async def list_studies(
    request: Request,
    pagination: Annotated[PaginationParams, Depends()],
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[PagedResponse[TuningStudyResponse]]:
    data = await _service(session).list_studies(pagination.page, pagination.page_size, payload.permissions)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.get("/studies/{study_id}", response_model=ApiResponse[TuningStudyResponse], summary="调优研究详情")
async def get_study(
    study_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[TuningStudyResponse]:
    data = await _service(session).get_study(study_id, payload.permissions)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.get(
    "/studies/{study_id}/trials",
    response_model=ApiResponse[list[TuningTrialResponse]],
    summary="试验列表",
)
async def list_trials(
    study_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[list[TuningTrialResponse]]:
    data = await _service(session).list_trials(study_id, payload.permissions)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.get(
    "/studies/{study_id}/best-params",
    response_model=ApiResponse[BestParamsResponse],
    summary="最优超参数",
)
async def get_best_params(
    study_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[BestParamsResponse]:
    data = await _service(session).get_best_params(study_id, payload.permissions)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.get(
    "/studies/{study_id}/visualization",
    response_model=ApiResponse[TuningVisualizationResponse],
    summary="调优可视化数据",
)
async def get_visualization(
    study_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[TuningVisualizationResponse]:
    data = await _service(session).get_visualization(study_id, payload.permissions)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))
