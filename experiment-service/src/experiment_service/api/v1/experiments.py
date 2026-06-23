"""实验跟踪 API。"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from experiment_service.core.deps import get_current_user_payload, get_db, get_trace_id, get_user_id
from experiment_service.schemas.experiment import (
    ExperimentCompareRequest,
    ExperimentCompareResponse,
    ExperimentCreate,
    ExperimentResponse,
    ExperimentRunCreate,
    ExperimentRunFinish,
    ExperimentRunResponse,
    MetricLogRequest,
    MetricPointResponse,
)
from experiment_service.services.experiment_service import ExperimentService
from platform_common.api.response import ApiResponse, PagedResponse
from platform_common.schemas.common import PaginationParams, TokenPayload

router = APIRouter(prefix="/experiments", tags=["实验跟踪"])


def _service(session: AsyncSession) -> ExperimentService:
    return ExperimentService(session)


@router.post("", response_model=ApiResponse[ExperimentResponse], summary="创建实验")
async def create_experiment(
    body: ExperimentCreate,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[ExperimentResponse]:
    data = await _service(session).create_experiment(body, get_user_id(payload), payload.permissions)
    return ApiResponse.success(data=data, message="实验已创建", trace_id=get_trace_id(request))


@router.get("", response_model=ApiResponse[PagedResponse[ExperimentResponse]], summary="实验列表")
async def list_experiments(
    request: Request,
    pagination: Annotated[PaginationParams, Depends()],
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[PagedResponse[ExperimentResponse]]:
    data = await _service(session).list_experiments(
        pagination.page, pagination.page_size, payload.permissions
    )
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.get("/{experiment_id}", response_model=ApiResponse[ExperimentResponse], summary="实验详情")
async def get_experiment(
    experiment_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[ExperimentResponse]:
    data = await _service(session).get_experiment(experiment_id, payload.permissions)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.get(
    "/{experiment_id}/runs",
    response_model=ApiResponse[list[ExperimentRunResponse]],
    summary="实验运行列表",
)
async def list_runs(
    experiment_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[list[ExperimentRunResponse]]:
    data = await _service(session).list_runs(experiment_id, payload.permissions)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.post(
    "/{experiment_id}/runs",
    response_model=ApiResponse[ExperimentRunResponse],
    summary="创建实验运行",
)
async def create_run(
    experiment_id: uuid.UUID,
    body: ExperimentRunCreate,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[ExperimentRunResponse]:
    data = await _service(session).create_run(experiment_id, body, payload.permissions)
    return ApiResponse.success(data=data, message="实验运行已创建", trace_id=get_trace_id(request))


@router.post(
    "/runs/{run_id}/metrics",
    response_model=ApiResponse[MetricPointResponse],
    summary="记录实验指标",
)
async def log_metric(
    run_id: uuid.UUID,
    body: MetricLogRequest,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[MetricPointResponse]:
    data = await _service(session).log_metric(run_id, body, payload.permissions)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.get(
    "/runs/{run_id}/metrics",
    response_model=ApiResponse[list[MetricPointResponse]],
    summary="实验指标历史",
)
async def get_run_metrics(
    run_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[list[MetricPointResponse]]:
    data = await _service(session).get_run_metrics(run_id, payload.permissions)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.post(
    "/runs/{run_id}/finish",
    response_model=ApiResponse[ExperimentRunResponse],
    summary="结束实验运行",
)
async def finish_run(
    run_id: uuid.UUID,
    body: ExperimentRunFinish,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[ExperimentRunResponse]:
    data = await _service(session).finish_run(run_id, body, payload.permissions)
    return ApiResponse.success(data=data, message="实验运行已结束", trace_id=get_trace_id(request))


@router.post("/compare", response_model=ApiResponse[ExperimentCompareResponse], summary="多运行对比")
async def compare_runs(
    body: ExperimentCompareRequest,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[ExperimentCompareResponse]:
    data = await _service(session).compare_runs(body, payload.permissions)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))
