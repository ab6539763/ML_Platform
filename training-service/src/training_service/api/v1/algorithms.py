"""算法目录 API。"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from platform_common.api.response import ApiResponse, PagedResponse
from platform_common.schemas.common import PaginationParams, TokenPayload
from training_service.core.deps import get_current_user_payload, get_db, get_trace_id
from training_service.schemas.training import AlgorithmResponse
from training_service.services.training_service import TrainingService

router = APIRouter(prefix="/algorithms", tags=["算法目录"])


def _service(session: AsyncSession) -> TrainingService:
    return TrainingService(session)


@router.get("", response_model=ApiResponse[PagedResponse[AlgorithmResponse]], summary="算法列表")
async def list_algorithms(
    request: Request,
    pagination: Annotated[PaginationParams, Depends()],
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
    category: str | None = Query(None, description="算法分类：classic / neural"),
) -> ApiResponse[PagedResponse[AlgorithmResponse]]:
    data = await _service(session).list_algorithms(
        pagination.page, pagination.page_size, payload.permissions, category=category
    )
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))


@router.get("/{name}", response_model=ApiResponse[AlgorithmResponse], summary="算法详情")
async def get_algorithm(
    name: str,
    request: Request,
    payload: Annotated[TokenPayload, Depends(get_current_user_payload)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[AlgorithmResponse]:
    data = await _service(session).get_algorithm(name, payload.permissions)
    return ApiResponse.success(data=data, trace_id=get_trace_id(request))
