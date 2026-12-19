import pytest

from app.core.config import settings
from app.services import insights as insights_svc
from app.services.ai import AIResult


class BadJSONProvider:
    """Always returns malformed JSON — exercises retry + fallback."""
    async def complete_json(self, prompt, *, timeout, max_retries):
        return AIResult(data={}, latency_ms=1, tokens=10, raw="not json {{{")

    async def complete_text(self, prompt, *, timeout, max_retries):
        return AIResult(data={}, latency_ms=1, tokens=10, raw="not json")


class FlakyProvider:
    """Fails once with malformed JSON, then returns valid insight JSON."""
    calls = 0

    async def complete_json(self, prompt, *, timeout, max_retries):
        FlakyProvider.calls += 1
        if FlakyProvider.calls == 1:
            return AIResult(data={}, latency_ms=1, tokens=5, raw="garbage")
        return AIResult(data={}, latency_ms=1, tokens=50, raw=(
            '{"objection": "timing", "suggested_responses": ["a", "b"],'
            ' "talking_point": "q?", "sentiment": "neutral", "confidence": 0.9}'))

    async def complete_text(self, prompt, *, timeout, max_retries):
        return AIResult(data={}, latency_ms=1, tokens=5, raw="{}")


@pytest.mark.asyncio
async def test_malformed_ai_json_falls_back(client, auth_headers, prospect, monkeypatch):
    monkeypatch.setattr(insights_svc, "get_provider", lambda: BadJSONProvider())
    call = (await client.post("/api/v1/calls", headers=auth_headers,
                              json={"prospect_id": prospect["id"]})).json()
    await client.post(f"/api/v1/calls/{call['id']}/transcript",
                      headers=auth_headers,
                      json={"speaker": "prospect", "text": "maybe later"})
    r = await client.post(f"/api/v1/calls/{call['id']}/insights",
                          headers=auth_headers, json={})
    assert r.status_code == 200
    body = r.json()
    # graceful fallback: generic advice, low confidence
    assert body["confidence"] <= 0.2
    assert body["suggested_responses"]


@pytest.mark.asyncio
async def test_ai_json_retry_recovers(client, auth_headers, prospect, monkeypatch):
    FlakyProvider.calls = 0
    monkeypatch.setattr(insights_svc, "get_provider", lambda: FlakyProvider())
    call = (await client.post("/api/v1/calls", headers=auth_headers,
                              json={"prospect_id": prospect["id"]})).json()
    await client.post(f"/api/v1/calls/{call['id']}/transcript",
                      headers=auth_headers,
                      json={"speaker": "prospect", "text": "call me next quarter"})
    r = await client.post(f"/api/v1/calls/{call['id']}/insights",
                          headers=auth_headers, json={})
    assert r.status_code == 200
    assert r.json()["objection"] == "timing"
    assert FlakyProvider.calls == 2  # retried once after bad JSON


@pytest.mark.asyncio
async def test_ai_rate_limit(client, monkeypatch):
    # unique user so the shared in-memory limiter starts clean
    tok = (await client.post("/api/v1/auth/dev-login",
                             json={"email": "ratelimit@x.com"})).json()["access_token"]
    auth_headers = {"Authorization": f"Bearer {tok}"}
    # prospect belongs to rep@example.com — create one for this user
    prospect = (await client.post("/api/v1/prospects", headers=auth_headers,
                                  json={"name": "RL Prospect"})).json()
    monkeypatch.setattr(settings, "ai_rate_limit_per_minute", 2)
    call = (await client.post("/api/v1/calls", headers=auth_headers,
                              json={"prospect_id": prospect["id"]})).json()
    await client.post(f"/api/v1/calls/{call['id']}/transcript",
                      headers=auth_headers,
                      json={"speaker": "rep", "text": "hi"})
    for _ in range(2):
        r = await client.post(f"/api/v1/calls/{call['id']}/insights",
                              headers=auth_headers, json={})
        assert r.status_code == 200
    r = await client.post(f"/api/v1/calls/{call['id']}/insights",
                          headers=auth_headers, json={})
    assert r.status_code == 429
    assert r.json()["error"]["code"] == "rate_limited"


@pytest.mark.asyncio
async def test_analytics_cache_hit(client, auth_headers, prospect):
    call = (await client.post("/api/v1/calls", headers=auth_headers,
                              json={"prospect_id": prospect["id"]})).json()
    await client.patch(f"/api/v1/calls/{call['id']}/end", headers=auth_headers)
    r1 = await client.get("/api/v1/analytics/overview", headers=auth_headers)
    r2 = await client.get("/api/v1/analytics/overview", headers=auth_headers)
    assert r1.json() == r2.json()
    assert r1.json()["total_calls"] == 1
