import os
import tempfile

os.environ.setdefault("DATABASE_URL", f"sqlite+aiosqlite:///{tempfile.mktemp(suffix='.db')}")
os.environ.setdefault("AI_PROVIDER", "mock")
os.environ.setdefault("AUTH_MODE", "dev")
os.environ.setdefault("JWT_SECRET", "test-secret")

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.db.models import Base
from app.db.session import engine
from app.main import app


@pytest_asyncio.fixture
async def client():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncClient(transport=ASGITransport(app=app),
                           base_url="http://test") as c:
        yield c
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def auth_headers(client):
    resp = await client.post("/api/v1/auth/dev-login",
                             json={"email": "rep@example.com"})
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def prospect(client, auth_headers):
    resp = await client.post("/api/v1/prospects", headers=auth_headers,
                             json={"name": "Jane Doe", "company": "Acme",
                                   "role": "VP Sales", "phone": "555-0100"})
    assert resp.status_code == 201
    return resp.json()
