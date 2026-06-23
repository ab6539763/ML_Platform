"""Seed default roles, permissions, and admin user."""

import asyncio
import os
import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from admin_service.models import Permission, ResourceQuota, Role, RolePermission, User
from platform_common.auth.password import hash_password

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://mlops:mlops@localhost:5432/mlops",
)

DEFAULT_PERMISSIONS = [
    ("dataset:read", "查看数据集", "dataset", "read"),
    ("dataset:write", "管理数据集", "dataset", "write"),
    ("training:read", "查看训练任务", "training", "read"),
    ("training:write", "创建训练任务", "training", "write"),
    ("training:manage", "管理训练任务", "training", "manage"),
    ("tuning:read", "查看超参调优", "tuning", "read"),
    ("tuning:write", "创建超参调优", "tuning", "write"),
    ("tuning:manage", "管理超参调优", "tuning", "manage"),
    ("experiment:read", "查看实验", "experiment", "read"),
    ("experiment:write", "管理实验", "experiment", "write"),
    ("model:read", "查看模型", "model", "read"),
    ("model:write", "注册模型", "model", "write"),
    ("model:deploy", "部署模型", "model", "deploy"),
    ("deploy:read", "查看部署", "deploy", "read"),
    ("deploy:write", "管理部署", "deploy", "write"),
    ("monitor:read", "查看监控", "monitor", "read"),
    ("admin:read", "查看系统管理", "admin", "read"),
    ("admin:write", "管理系统", "admin", "write"),
]

DEFAULT_ROLES = {
    "admin": {"description": "系统管理员", "permissions": ["*"]},
    "ml_engineer": {
        "description": "机器学习工程师",
        "permissions": [
            "dataset:read", "dataset:write",
            "training:read", "training:write", "training:manage",
            "tuning:read", "tuning:write", "tuning:manage",
            "experiment:read", "experiment:write",
            "model:read", "model:write", "model:deploy",
            "deploy:read", "deploy:write", "monitor:read",
        ],
    },
    "data_scientist": {
        "description": "数据科学家",
        "permissions": [
            "dataset:read", "dataset:write",
            "training:read", "training:write",
            "tuning:read", "tuning:write",
            "experiment:read", "experiment:write",
            "model:read", "monitor:read",
        ],
    },
    "viewer": {
        "description": "只读用户",
        "permissions": [
            "dataset:read", "training:read", "tuning:read",
            "experiment:read", "model:read",
            "deploy:read", "monitor:read",
        ],
    },
}


async def seed() -> None:
    """Insert seed data if not present."""
    engine = create_async_engine(DATABASE_URL)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as session:
        existing = await session.execute(select(User).where(User.username == "admin"))
        if existing.scalar_one_or_none():
            print("Seed data already exists, skipping.")
            await engine.dispose()
            return

        now = datetime.now(UTC)
        permissions: dict[str, Permission] = {}
        for code, name, resource, action in DEFAULT_PERMISSIONS:
            perm = Permission(
                id=uuid.uuid4(),
                code=code,
                name=name,
                resource=resource,
                action=action,
                created_at=now,
            )
            permissions[code] = perm
            session.add(perm)

        roles: dict[str, Role] = {}
        for role_name, cfg in DEFAULT_ROLES.items():
            role = Role(
                id=uuid.uuid4(),
                name=role_name,
                description=cfg["description"],
                is_system=True,
            )
            roles[role_name] = role
            session.add(role)

        await session.flush()

        for role_name, cfg in DEFAULT_ROLES.items():
            role = roles[role_name]
            if "*" in cfg["permissions"]:
                for perm in permissions.values():
                    session.add(
                        RolePermission(
                            id=uuid.uuid4(),
                            role_id=role.id,
                            permission_id=perm.id,
                            created_at=now,
                        )
                    )
            else:
                for code in cfg["permissions"]:
                    session.add(
                        RolePermission(
                            id=uuid.uuid4(),
                            role_id=role.id,
                            permission_id=permissions[code].id,
                            created_at=now,
                        )
                    )

        admin_user = User(
            id=uuid.uuid4(),
            username="admin",
            email="admin@mlops.local",
            password_hash=hash_password("admin123"),
            full_name="System Administrator",
            is_active=True,
            is_superuser=True,
            roles=[roles["admin"]],
        )
        session.add(admin_user)
        await session.flush()
        session.add(ResourceQuota(user_id=admin_user.id))

        await session.commit()
        print("Seed data created successfully.")
        print("  Default admin user: admin / admin123")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
