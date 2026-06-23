"""启动时将 algorithm-zoo 注册表同步到数据库。"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from algorithm_zoo import list_algorithms
from training_service.models import Algorithm


async def sync_algorithms(session: AsyncSession) -> int:
    """将 Zoo 中的算法元数据写入 training.algorithms 表。"""
    count = 0
    for meta in list_algorithms():
        result = await session.execute(select(Algorithm).where(Algorithm.name == meta["name"]))
        existing = result.scalar_one_or_none()
        if existing:
            existing.display_name = meta["display_name"]
            existing.category = meta["category"]
            existing.description = meta.get("description")
            existing.framework = meta["framework"]
            existing.parameter_schema = meta.get("parameter_schema", {})
            existing.is_active = True
        else:
            session.add(
                Algorithm(
                    id=uuid.uuid4(),
                    name=meta["name"],
                    display_name=meta["display_name"],
                    category=meta["category"],
                    description=meta.get("description"),
                    framework=meta["framework"],
                    parameter_schema=meta.get("parameter_schema", {}),
                    is_active=True,
                )
            )
        count += 1
    await session.commit()
    return count
