import pytest


@pytest.mark.asyncio
async def test_playbook_crud(client, auth_headers):
    r = await client.post("/api/v1/playbooks", headers=auth_headers, json={
        "name": "Pricing pitch", "kind": "pitch",
        "content": "Lead with ROI..."})
    assert r.status_code == 201
    pid = r.json()["id"]

    r = await client.get("/api/v1/playbooks", headers=auth_headers,
                         params={"kind": "pitch"})
    assert r.json()["total"] == 1

    r = await client.put(f"/api/v1/playbooks/{pid}", headers=auth_headers,
                         json={"is_active": False})
    assert r.json()["is_active"] is False

    r = await client.delete(f"/api/v1/playbooks/{pid}", headers=auth_headers)
    assert r.status_code == 204


@pytest.mark.asyncio
async def test_analytics_overview(client, auth_headers, prospect):
    call = (await client.post("/api/v1/calls", headers=auth_headers,
                              json={"prospect_id": prospect["id"]})).json()
    cid = call["id"]
    await client.post(f"/api/v1/calls/{cid}/transcript", headers=auth_headers,
                      json={"speaker": "prospect",
                            "text": "Your price is too high, we use a competitor"})
    await client.post(f"/api/v1/calls/{cid}/insights", headers=auth_headers, json={})
    await client.patch(f"/api/v1/calls/{cid}/end", headers=auth_headers,
                       json={"outcome": "follow-up-scheduled"})
    await client.post(f"/api/v1/calls/{cid}/summary", headers=auth_headers)

    r = await client.get("/api/v1/analytics/overview", headers=auth_headers)
    assert r.status_code == 200
    data = r.json()
    assert data["total_calls"] == 1
    assert data["total_prospects"] == 1
    assert "price" in data["objections_by_type"] or "competitor" in data["objections_by_type"]
    assert data["calls_per_day"]
    assert data["conversion_rate"] > 0
