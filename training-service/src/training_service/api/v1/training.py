"""训练任务 API。"""

from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from platform_common.api.response import ApiResponse, PagedResponse
from platform_common.auth.rbac import require_permission
from platform_common.schemas.common import PaginationParams, TokenPayload
from training_service.core.deps import get_current_user_payload, get_db, get_redis, get_trace_id, get_user_id
from training_service.schemas.training import (
    CheckpointResponse,
    TrainingJobCreate,
    TrainingJobResponse,
    TrainingMetricPoint,
)
from training_service.services.training_service import TrainingService

router = APIRouter(prefix="/training", tags=["训练任务"])


def _auth_token(authorization: Annotated[str | None, Header()] = None) -> str:
    return (authorization or "").removeprefix("Bearer ").strip()


def _service(session: AsyncSession) -> TrainingService:
    return TrainingService(session)


@router.post("/jobs", response_model=ApiResponse[TrainingJobResponse], summary="创建训练任务")
async def create_training_job(
    body: TrainingJobCreate,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
    token: Annotated[str, Depends(_auth_token)],
) -> ApiResponse[TrainingJobResponse]:
    data = await _service(session).create_job(body, get_user_id(payload), payload.permissions, token)
    return ApiResponse.success(data=data, message="训练任务已创建", trace_id=get_trace_id(request))


@router.get("/jobs", response_model=ApiResponse[PagedResponse[TrainingJobResponse]], summary="训练任务列表")
async def list_training_jobs(
    request: Request,
    pagination: Annotated[PaginationParams, Depends()],
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
    status: str | None = Query(None, description="按状态筛选"),
) -> ApiResponse[PagedResponse[TrainingJobResponse]]:
    data = await _service(session).list_jobs(
        pagination.page, pagination.page_size, payload.permissions, status=status
    )
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.get("/jobs/{job_id}", response_model=ApiResponse[TrainingJobResponse], summary="训练任务详情")
async def get_training_job(
    job_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[TrainingJobResponse]:
    data = await _service(session).get_job(job_id, payload.permissions)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.post("/jobs/{job_id}/cancel", response_model=ApiResponse[TrainingJobResponse], summary="取消训练任务")
async def cancel_training_job(
    job_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[TrainingJobResponse]:
    data = await _service(session).cancel_job(job_id, payload.permissions)
    return ApiResponse.success(data=data, message="训练任务已取消", trace_id=get_trace_id(request))


@router.post("/jobs/{job_id}/resume", response_model=ApiResponse[TrainingJobResponse], summary="断点续训")
async def resume_training_job(
    job_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
    token: Annotated[str, Depends(_auth_token)],
) -> ApiResponse[TrainingJobResponse]:
    data = await _service(session).resume_job(job_id, get_user_id(payload), payload.permissions, token)
    return ApiResponse.success(data=data, message="续训任务已创建", trace_id=get_trace_id(request))


@router.get(
    "/jobs/{job_id}/metrics",
    response_model=ApiResponse[list[TrainingMetricPoint]],
    summary="训练指标历史",
)
async def list_job_metrics(
    job_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[list[TrainingMetricPoint]]:
    data = await _service(session).list_metrics(job_id, payload.permissions)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.get(
    "/jobs/{job_id}/checkpoints",
    response_model=ApiResponse[list[CheckpointResponse]],
    summary="检查点列表",
)
async def list_job_checkpoints(
    job_id: uuid.UUID,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[list[CheckpointResponse]]:
    data = await _service(session).list_checkpoints(job_id, payload.permissions)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.get("/jobs/{job_id}/metrics/stream", summary="SSE 实时训练指标")
async def stream_job_metrics(
    job_id: uuid.UUID,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
) -> StreamingResponse:
    """通过 Server-Sent Events 推送训练过程中的实时指标与日志。"""
    require_permission(payload.permissions, "training:read")

    async def event_generator() -> AsyncGenerator[str, None]:
        redis = await get_redis()
        pubsub = redis.pubsub()
        channel = f"training:metrics:{job_id}"
        await pubsub.subscribe(channel)
        try:
            yield f"data: {json.dumps({'type': 'connected', 'job_id': str(job_id)}, ensure_ascii=False)}\n\n"
            while True:
                message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                if message and message["type"] == "message":
                    raw = message["data"]
                    if isinstance(raw, bytes):
                        raw = raw.decode("utf-8")
                    yield f"data: {raw}\n\n"
                    try:
                        data = json.loads(raw)
                        if data.get("type") == "status" and data.get("status") in {
                            "completed",
                            "failed",
                            "cancelled",
                        }:
                            break
                    except json.JSONDecodeError:
                        pass
                await asyncio.sleep(0.05)
        finally:
            await pubsub.unsubscribe(channel)
            await pubsub.aclose()

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
