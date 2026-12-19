import pytest


@pytest.mark.asyncio
async def test_crud_lifecycle(client, auth_headers):
    r = await client.post("/api/v1/prospects", headers=auth_headers, json={
        "name": "John Smith", "company": "Globex", "role": "CTO",
        "email": "john@globex.com", "status": "new"})
    assert r.status_code == 201
    pid = r.json()["id"]

    r = await client.get(f"/api/v1/prospects/{pid}", headers=auth_headers)
    assert r.json()["name"] == "John Smith"

    r = await client.put(f"/api/v1/prospects/{pid}", headers=auth_headers,
                         json={"status": "contacted", "notes": "Interested"})
    assert r.json()["status"] == "contacted"

    r = await client.get("/api/v1/prospects", headers=auth_headers,
                         params={"status": "contacted"})
    assert r.json()["total"] == 1

    r = await client.delete(f"/api/v1/prospects/{pid}", headers=auth_headers)
    assert r.status_code == 204
    r = await client.get(f"/api/v1/prospects/{pid}", headers=auth_headers)
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_prospect_isolation_between_users(client, auth_headers):
    r1 = await client.post("/api/v1/auth/dev-login", json={"email": "u1@x.com"})
    h1 = {"Authorization": f"Bearer {r1.json()['access_token']}"}
    r2 = await client.post("/api/v1/auth/dev-login", json={"email": "u2@x.com"})
    h2 = {"Authorization": f"Bearer {r2.json()['access_token']}"}

    p = (await client.post("/api/v1/prospects", headers=h1,
                           json={"name": "Secret"})).json()
    r = await client.get(f"/api/v1/prospects/{p['id']}", headers=h2)
    assert r.status_code == 404
    r = await client.get("/api/v1/prospects", headers=h2)
    assert r.json()["total"] == 0


@pytest.mark.asyncio
async def test_validation_error_envelope(client, auth_headers):
    r = await client.post("/api/v1/prospects", headers=auth_headers,
                          json={"name": ""})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation"


@pytest.mark.asyncio
async def test_pagination(client, auth_headers):
    for i in range(5):
        await client.post("/api/v1/prospects", headers=auth_headers,
                          json={"name": f"P{i}"})
    r = await client.get("/api/v1/prospects", headers=auth_headers,
                         params={"page": 2, "page_size": 2})
    body = r.json()
    assert body["total"] == 5
    assert len(body["items"]) == 2
    assert body["page"] == 2
