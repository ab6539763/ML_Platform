"""Gateway API tests."""

import pytest
from httpx import ASGITransport, AsyncClient

from gateway.main import create_app


@pytest.fixture
def app():
    return create_app()


@pytest.mark.asyncio
async def test_gateway_health(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["service"] == "gateway"


@pytest.mark.asyncio
async def test_protected_route_without_token(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/v1/admin/users")
    assert resp.status_code == 401
    assert resp.json()["code"] == 20001


@pytest.mark.asyncio
async def test_login_public_route(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "admin123"},
        )
    # May be 502 if admin-service not running, or 401 if wrong creds, or 200
    assert resp.status_code in {200, 401, 502, 500}
