"""Tests for OIDC auth routes and health endpoints."""

import pytest
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.core import oidc as oidc_module
from app.core.oidc import OIDCUser


# ── Health check ───────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_healthz_returns_ok():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/healthz")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"


@pytest.mark.asyncio
async def test_health_returns_ok():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


# ── /me endpoint ───────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_me_without_token_returns_401():
    """Without a token and without auth bypass, /me should return 401."""
    # The default test settings have AUTHENTIK_ISSUER_URL="" and
    # DEV_MODE_SKIP_AUTH=False, so the require_oidc_user dependency raises 401
    # when no credentials are supplied.
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/me")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_me_with_dependency_override():
    """With dependency_overrides, /me returns the injected user."""

    async def mock_require_oidc_user():
        return OIDCUser(
            sub="dev-user-001",
            email="dev@example.com",
            name="Dev User",
            groups=["developers"],
        )

    app.dependency_overrides[oidc_module.require_oidc_user] = mock_require_oidc_user

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/me")
        assert response.status_code == 200
        data = response.json()
        assert data["sub"] == "dev-user-001"
        assert data["email"] == "dev@example.com"
        assert data["groups"] == ["developers"]
    finally:
        app.dependency_overrides.clear()

