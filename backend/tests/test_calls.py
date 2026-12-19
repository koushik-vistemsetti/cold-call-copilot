import pytest


async def _start_call(client, headers, prospect):
    r = await client.post("/api/v1/calls", headers=headers,
                          json={"prospect_id": prospect["id"]})
    assert r.status_code == 201, r.text
    return r.json()


@pytest.mark.asyncio
async def test_full_call_flow(client, auth_headers, prospect):
    call = await _start_call(client, auth_headers, prospect)
    cid = call["id"]
    assert call["status"] == "active"

    # transcript segments
    for speaker, text in [("rep", "Hi Jane, this is Sam from Acme"),
                          ("prospect", "We're not interested right now, price is a concern"),
                          ("rep", "I understand — can I ask what budget range works?")]:
        r = await client.post(f"/api/v1/calls/{cid}/transcript",
                              headers=auth_headers,
                              json={"speaker": speaker, "text": text})
        assert r.status_code == 201, r.text

    segs = (await client.get(f"/api/v1/calls/{cid}/transcript",
                             headers=auth_headers)).json()
    assert len(segs) == 3
    assert [s["seq"] for s in segs] == [1, 2, 3]

    # insight (mock provider detects "price")
    r = await client.post(f"/api/v1/calls/{cid}/insights", headers=auth_headers,
                          json={})
    assert r.status_code == 200
    insight = r.json()
    assert insight["objection"] == "price"
    assert len(insight["suggested_responses"]) >= 2
    assert insight["sentiment"] in ("positive", "neutral", "negative")
    assert insight["latency_ms"] >= 0

    # SSE variant
    r = await client.post(f"/api/v1/calls/{cid}/insights/stream",
                          headers=auth_headers, json={})
    assert r.status_code == 200
    assert "event: insight" in r.text
    assert '"objection": "price"' in r.text or '"objection":"price"' in r.text

    # end + summary
    r = await client.patch(f"/api/v1/calls/{cid}/end", headers=auth_headers,
                           json={"outcome": "follow-up-scheduled"})
    assert r.json()["status"] == "ended"
    assert r.json()["outcome"] == "follow-up-scheduled"

    r = await client.post(f"/api/v1/calls/{cid}/summary", headers=auth_headers)
    assert r.status_code == 200
    summary = r.json()
    assert summary["call_id"] == cid
    assert summary["summary"]

    # editable
    r = await client.put(f"/api/v1/calls/{cid}/summary", headers=auth_headers,
                         json={"next_steps": ["Custom step"]})
    assert r.json()["next_steps"] == ["Custom step"]

    # transcript rejected after end
    r = await client.post(f"/api/v1/calls/{cid}/transcript", headers=auth_headers,
                          json={"speaker": "rep", "text": "late"})
    assert r.status_code == 409


@pytest.mark.asyncio
async def test_concurrent_call_rejected(client, auth_headers, prospect):
    await _start_call(client, auth_headers, prospect)
    r = await client.post("/api/v1/calls", headers=auth_headers,
                          json={"prospect_id": prospect["id"]})
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "conflict"


@pytest.mark.asyncio
async def test_empty_transcript_insight_fallback(client, auth_headers, prospect):
    call = await _start_call(client, auth_headers, prospect)
    r = await client.post(f"/api/v1/calls/{call['id']}/insights",
                          headers=auth_headers, json={})
    assert r.status_code == 200
    assert r.json()["sentiment"] == "neutral"


@pytest.mark.asyncio
async def test_call_isolation(client, auth_headers, prospect):
    call = await _start_call(client, auth_headers, prospect)
    r2 = await client.post("/api/v1/auth/dev-login", json={"email": "other@x.com"})
    h2 = {"Authorization": f"Bearer {r2.json()['access_token']}"}
    r = await client.get(f"/api/v1/calls/{call['id']}", headers=h2)
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_idempotent_transcript(client, auth_headers, prospect):
    call = await _start_call(client, auth_headers, prospect)
    key = {"Idempotency-Key": "seg-1"}
    body = {"speaker": "rep", "text": "hello"}
    r1 = await client.post(f"/api/v1/calls/{call['id']}/transcript",
                           headers={**auth_headers, **key}, json=body)
    r2 = await client.post(f"/api/v1/calls/{call['id']}/transcript",
                           headers={**auth_headers, **key}, json=body)
    assert r1.json()["id"] == r2.json()["id"]
    segs = (await client.get(f"/api/v1/calls/{call['id']}/transcript",
                             headers=auth_headers)).json()
    assert len(segs) == 1


@pytest.mark.asyncio
async def test_call_list_and_filters(client, auth_headers, prospect):
    call = await _start_call(client, auth_headers, prospect)
    await client.patch(f"/api/v1/calls/{call['id']}/end", headers=auth_headers)
    r = await client.get("/api/v1/calls", headers=auth_headers,
                         params={"status": "ended"})
    assert r.json()["total"] == 1
    r = await client.get("/api/v1/calls", headers=auth_headers,
                         params={"prospect_id": prospect["id"]})
    assert r.json()["items"][0]["prospect"]["name"] == "Jane Doe"
