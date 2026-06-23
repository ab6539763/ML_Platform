"""Admin service API tests."""

import os
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from admin_service.main import create_app
from admin_service.models import Permission, ResourceQuota, Role, RolePermission, User
from admin_service.seed import DEFAULT_PERMISSIONS, DEFAULT_ROLES
from platform_common.auth.password import hash_password
from platform_common.db.base import Base

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://mlops:mlops@localhost:5432/mlops_test",
)


@pytest_asyncio.fixture
async def engine():
    """Create test database engine."""
    eng = create_async_engine(TEST_DATABASE_URL)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.execute(__import__("sqlalchemy").text("CREATE SCHEMA IF NOT EXISTS admin"))
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest_asyncio.fixture
async def session(engine):
    """Provide test database session."""
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as sess:
        yield sess


@pytest_asyncio.fixture
async def seeded_session(session):
    """Seed roles, permissions, and admin user."""
    import uuid
    from datetime import UTC, datetime

    now = datetime.now(UTC)
    permissions = {}
    for code, name, resource, action in DEFAULT_PERMISSIONS:
        perm = Permission(
            id=uuid.uuid4(), code=code, name=name, resource=resource, action=action, created_at=now
        )
        permissions[code] = perm
        session.add(perm)

    roles = {}
    for role_name, cfg in DEFAULT_ROLES.items():
        role = Role(id=uuid.uuid4(), name=role_name, description=cfg["description"], is_system=True)
        roles[role_name] = role
        session.add(role)
    await session.flush()

    for role_name, cfg in DEFAULT_ROLES.items():
        role = roles[role_name]
        perm_codes = list(permissions.keys()) if "*" in cfg["permissions"] else cfg["permissions"]
        for code in perm_codes:
            session.add(
                RolePermission(
                    id=uuid.uuid4(),
                    role_id=role.id,
                    permission_id=permissions[code].id,
                    created_at=now,
                )
            )

    admin = User(
        id=uuid.uuid4(),
        username="admin",
        email="admin@test.local",
        password_hash=hash_password("admin123"),
        is_active=True,
        is_superuser=True,
        roles=[roles["admin"]],
    )
    session.add(admin)
    await session.flush()
    session.add(ResourceQuota(user_id=admin.id))
    await session.commit()
    return session


@pytest_asyncio.fixture
async def client(engine, seeded_session):
    """HTTP test client with test database."""
    from admin_service.core.deps import get_db

    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with factory() as sess:
            try:
                yield sess
                await sess.commit()
            except Exception:
                await sess.rollback()
                raise

    app = create_app()
    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_health(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["status"] == "healthy"


@pytest.mark.asyncio
async def test_login_success(client, seeded_session):
    resp = await client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    assert "access_token" in body["data"]
    assert "refresh_token" in body["data"]


@pytest.mark.asyncio
async def test_login_invalid_password(client, seeded_session):
    resp = await client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "wrong12"},
    )
    assert resp.status_code == 401
    assert resp.json()["code"] == 20004


@pytest.mark.asyncio
async def test_me_requires_auth(client):
    resp = await client.get("/api/v1/auth/me")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_me_with_token(client, seeded_session):
    login = await client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    token = login.json()["data"]["access_token"]
    resp = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["username"] == "admin"


@pytest.mark.asyncio
async def test_list_users(client, seeded_session):
    login = await client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    token = login.json()["data"]["access_token"]
    resp = await client.get(
        "/api/v1/admin/users",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["meta"]["total"] >= 1
