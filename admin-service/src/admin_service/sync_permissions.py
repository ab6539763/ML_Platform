"""增量同步权限（支持已存在的数据库）。"""

import asyncio
import os
import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from admin_service.models import Permission, Role, RolePermission
from admin_service.seed import DEFAULT_PERMISSIONS, DEFAULT_ROLES

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://mlops:mlops@localhost:5432/mlops",
)


async def upsert_permissions(session: AsyncSession) -> int:
    """插入缺失权限，返回新增数量。"""
    count = 0
    now = datetime.now(UTC)
    for code, name, resource, action in DEFAULT_PERMISSIONS:
        result = await session.execute(select(Permission).where(Permission.code == code))
        if result.scalar_one_or_none() is None:
            session.add(
                Permission(
                    id=uuid.uuid4(),
                    code=code,
                    name=name,
                    resource=resource,
                    action=action,
                    created_at=now,
                )
            )
            count += 1
    await session.flush()
    return count


async def sync_role_permissions(session: AsyncSession) -> None:
    """为系统角色补充缺失的权限关联。"""
    perms_result = await session.execute(select(Permission))
    permissions = {p.code: p for p in perms_result.scalars().all()}
    roles_result = await session.execute(select(Role).where(Role.is_system.is_(True)))
    roles = {r.name: r for r in roles_result.scalars().all()}
    now = datetime.now(UTC)

    for role_name, cfg in DEFAULT_ROLES.items():
        role = roles.get(role_name)
        if role is None:
            continue
        existing = await session.execute(
            select(RolePermission.permission_id).where(RolePermission.role_id == role.id)
        )
        existing_ids = set(existing.scalars().all())
        target_codes = list(permissions.keys()) if "*" in cfg["permissions"] else cfg["permissions"]
        for code in target_codes:
            perm = permissions.get(code)
            if perm and perm.id not in existing_ids:
                session.add(
                    RolePermission(
                        id=uuid.uuid4(),
                        role_id=role.id,
                        permission_id=perm.id,
                        created_at=now,
                    )
                )


async def main() -> None:
    engine = create_async_engine(DATABASE_URL)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        added = await upsert_permissions(session)
        await sync_role_permissions(session)
        await session.commit()
        print(f"权限同步完成，新增 {added} 条权限。")
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
