import pytest


@pytest.mark.asyncio
async def test_health(client):
    r = await client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_ready(client):
    r = await client.get("/api/v1/ready")
    assert r.status_code == 200
    assert r.json()["status"] == "ready"


@pytest.mark.asyncio
async def test_dev_login_and_verify(client):
    r = await client.post("/api/v1/auth/dev-login", json={"email": "a@b.com"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    r2 = await client.post("/api/v1/auth/verify", json={"token": token})
    assert r2.status_code == 200
    assert r2.json()["email"] == "a@b.com"


@pytest.mark.asyncio
async def test_verify_rejects_bad_token(client):
    r = await client.post("/api/v1/auth/verify", json={"token": "bad"})
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "unauthorized"


@pytest.mark.asyncio
async def test_protected_route_requires_auth(client):
    r = await client.get("/api/v1/prospects")
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "unauthorized"
