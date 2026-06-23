"""Feature data access layer."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from feature_service.models import FeatureDefinition, FeaturePipeline, FeatureSet
from platform_common.constants.error_codes import ErrorCode
from platform_common.exceptions.base import NotFoundError


class FeatureRepository:
    """Repository for feature entities."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_feature_set_by_name(self, name: str) -> FeatureSet | None:
        stmt = select(FeatureSet).where(FeatureSet.name == name, FeatureSet.deleted_at.is_(None))
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def require_feature_set(self, feature_set_id: uuid.UUID) -> FeatureSet:
        stmt = (
            select(FeatureSet)
            .options(selectinload(FeatureSet.definitions))
            .where(FeatureSet.id == feature_set_id, FeatureSet.deleted_at.is_(None))
        )
        result = await self._session.execute(stmt)
        fs = result.scalar_one_or_none()
        if fs is None:
            raise NotFoundError(message="Feature set not found", code=ErrorCode.NOT_FOUND)
        return fs

    async def create_feature_set(self, feature_set: FeatureSet) -> FeatureSet:
        self._session.add(feature_set)
        await self._session.flush()
        return feature_set

    async def list_feature_sets(self, page: int, page_size: int) -> tuple[list[FeatureSet], int]:
        count_stmt = select(func.count()).select_from(FeatureSet).where(FeatureSet.deleted_at.is_(None))
        total = (await self._session.execute(count_stmt)).scalar_one()
        stmt = (
            select(FeatureSet)
            .options(selectinload(FeatureSet.definitions))
            .where(FeatureSet.deleted_at.is_(None))
            .order_by(FeatureSet.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def create_definition(self, definition: FeatureDefinition) -> FeatureDefinition:
        self._session.add(definition)
        await self._session.flush()
        return definition

    async def create_pipeline(self, pipeline: FeaturePipeline) -> FeaturePipeline:
        self._session.add(pipeline)
        await self._session.flush()
        return pipeline

    async def require_pipeline(self, pipeline_id: uuid.UUID) -> FeaturePipeline:
        stmt = select(FeaturePipeline).where(FeaturePipeline.id == pipeline_id)
        result = await self._session.execute(stmt)
        pipeline = result.scalar_one_or_none()
        if pipeline is None:
            raise NotFoundError(message="Feature pipeline not found", code=ErrorCode.NOT_FOUND)
        return pipeline

    async def list_pipelines(self, page: int, page_size: int) -> tuple[list[FeaturePipeline], int]:
        count_stmt = select(func.count()).select_from(FeaturePipeline)
        total = (await self._session.execute(count_stmt)).scalar_one()
        stmt = (
            select(FeaturePipeline)
            .order_by(FeaturePipeline.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total
