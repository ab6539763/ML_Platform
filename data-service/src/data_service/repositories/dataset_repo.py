"""Dataset data access layer."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from data_service.models import (
    DataQualityReport,
    Dataset,
    DatasetStatistics,
    DatasetVersion,
)
from platform_common.constants.error_codes import ErrorCode
from platform_common.exceptions.base import NotFoundError


class DatasetRepository:
    """Repository for dataset operations."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, dataset_id: uuid.UUID) -> Dataset | None:
        stmt = (
            select(Dataset)
            .options(selectinload(Dataset.versions))
            .where(Dataset.id == dataset_id, Dataset.deleted_at.is_(None))
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_name(self, name: str) -> Dataset | None:
        stmt = select(Dataset).where(Dataset.name == name, Dataset.deleted_at.is_(None))
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_datasets(self, page: int, page_size: int) -> tuple[list[Dataset], int]:
        count_stmt = select(func.count()).select_from(Dataset).where(Dataset.deleted_at.is_(None))
        total = (await self._session.execute(count_stmt)).scalar_one()
        stmt = (
            select(Dataset)
            .options(selectinload(Dataset.versions))
            .where(Dataset.deleted_at.is_(None))
            .order_by(Dataset.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def create(self, dataset: Dataset) -> Dataset:
        self._session.add(dataset)
        await self._session.flush()
        return dataset

    async def get_version(self, version_id: uuid.UUID) -> DatasetVersion | None:
        stmt = (
            select(DatasetVersion)
            .options(
                selectinload(DatasetVersion.statistics),
                selectinload(DatasetVersion.quality_report),
            )
            .where(DatasetVersion.id == version_id)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_version_by_dataset(
        self, dataset_id: uuid.UUID, version: str
    ) -> DatasetVersion | None:
        stmt = select(DatasetVersion).where(
            DatasetVersion.dataset_id == dataset_id,
            DatasetVersion.version == version,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_versions(self, dataset_id: uuid.UUID) -> list[DatasetVersion]:
        stmt = (
            select(DatasetVersion)
            .where(DatasetVersion.dataset_id == dataset_id)
            .order_by(DatasetVersion.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def create_version(self, version: DatasetVersion) -> DatasetVersion:
        self._session.add(version)
        await self._session.flush()
        return version

    async def save_statistics(self, stats: DatasetStatistics) -> DatasetStatistics:
        self._session.add(stats)
        await self._session.flush()
        return stats

    async def save_quality_report(self, report: DataQualityReport) -> DataQualityReport:
        self._session.add(report)
        await self._session.flush()
        return report

    async def soft_delete(self, dataset: Dataset) -> None:
        from platform_common.utils.helpers import utc_now

        dataset.deleted_at = utc_now()

    async def require_dataset(self, dataset_id: uuid.UUID) -> Dataset:
        dataset = await self.get_by_id(dataset_id)
        if dataset is None:
            raise NotFoundError(message="Dataset not found", code=ErrorCode.NOT_FOUND)
        return dataset

    async def require_version(self, version_id: uuid.UUID) -> DatasetVersion:
        version = await self.get_version(version_id)
        if version is None:
            raise NotFoundError(message="Dataset version not found", code=ErrorCode.NOT_FOUND)
        return version
