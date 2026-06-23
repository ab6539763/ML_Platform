"""Data service tests."""

import io
import os
import uuid
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from data_service.core.deps import get_db
from data_service.main import create_app
from data_service.models import Dataset
from data_service.services.dataset_service import DatasetService
from data_service.services.parser import compute_checksum, load_dataframe, schema_from_dataframe
from data_service.services.quality import assess_quality
from data_service.services.statistics import compute_column_stats, compute_summary
from platform_common.db.base import Base

TEST_DB = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://mlops:mlops@localhost:5432/mlops_test",
)


class InMemoryStorage:
    """In-memory storage for tests."""

    def __init__(self) -> None:
        self._store: dict[str, bytes] = {}

    def upload_bytes(self, object_name: str, data: bytes, content_type: str) -> str:
        self._store[object_name] = data
        return f"test-bucket/{object_name}"

    def download_bytes(self, object_name: str) -> bytes:
        return self._store[object_name]


@pytest.fixture
def sample_csv() -> bytes:
    return b"name,age,city\nAlice,30,Beijing\nBob,25,Shanghai\nCharlie,,Guangzhou\nAlice,30,Beijing\n"


def test_load_dataframe(sample_csv):
    df = load_dataframe(sample_csv, "csv")
    assert len(df) == 4
    assert list(df.columns) == ["name", "age", "city"]


def test_compute_statistics(sample_csv):
    df = load_dataframe(sample_csv, "csv")
    stats = compute_column_stats(df)
    assert "age" in stats
    assert stats["age"]["null_count"] == 1


def test_assess_quality(sample_csv):
    df = load_dataframe(sample_csv, "csv")
    score, issues, recs = assess_quality(df)
    assert 0 <= score <= 100
    assert any(i["type"] == "duplicate_rows" for i in issues)


@pytest_asyncio.fixture
async def engine():
    eng = create_async_engine(TEST_DB)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.execute(__import__("sqlalchemy").text("CREATE SCHEMA IF NOT EXISTS data"))
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest_asyncio.fixture
async def client(engine, monkeypatch):
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    storage = InMemoryStorage()

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with factory() as sess:
            try:
                yield sess
                await sess.commit()
            except Exception:
                await sess.rollback()
                raise

    monkeypatch.setattr("data_service.services.storage.get_storage_client", lambda: storage)
    monkeypatch.setattr("data_service.api.v1.datasets.get_storage_client", lambda: storage)

    app = create_app()
    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac, storage
    app.dependency_overrides.clear()


def _make_token() -> str:
    from platform_common.auth.jwt import JWTManager
    from data_service.core.config import get_settings

    return JWTManager(get_settings()).create_access_token(
        user_id=str(uuid.uuid4()),
        username="tester",
        permissions=["*"],
    )


@pytest.mark.asyncio
async def test_create_and_upload_dataset(client, sample_csv):
    ac, storage = client
    token = _make_token()
    headers = {"Authorization": f"Bearer {token}"}

    create_resp = await ac.post(
        "/api/v1/datasets",
        json={"name": "test-ds", "description": "demo", "format": "csv", "tags": ["demo"]},
        headers=headers,
    )
    assert create_resp.status_code == 200
    dataset_id = create_resp.json()["data"]["id"]

    files = {"file": ("data.csv", io.BytesIO(sample_csv), "text/csv")}
    upload_resp = await ac.post(
        f"/api/v1/datasets/{dataset_id}/versions/upload",
        headers=headers,
        files=files,
    )
    assert upload_resp.status_code == 200
    body = upload_resp.json()["data"]
    assert body["status"] == "ready"
    assert body["row_count"] == 4

    version_id = body["id"]
    stats_resp = await ac.get(
        f"/api/v1/datasets/versions/{version_id}/statistics",
        headers=headers,
    )
    assert stats_resp.status_code == 200
    assert "column_stats" in stats_resp.json()["data"]

    quality_resp = await ac.get(
        f"/api/v1/datasets/versions/{version_id}/quality-report",
        headers=headers,
    )
    assert quality_resp.status_code == 200
    assert quality_resp.json()["data"]["overall_score"] is not None

    preview_resp = await ac.get(
        f"/api/v1/datasets/versions/{version_id}/preview",
        headers=headers,
        params={"page": 1, "page_size": 2},
    )
    assert preview_resp.status_code == 200
    assert len(preview_resp.json()["data"]["rows"]) == 2
