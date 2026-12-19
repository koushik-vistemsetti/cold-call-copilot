import httpx
import pytest

from app.prompts import load_prompt, render_insight, render_summary
from app.services import ai as ai_svc
from app.services.insights import _extract_json


def test_extract_json_plain():
    assert _extract_json('{"a": 1}') == {"a": 1}


def test_extract_json_markdown_fence():
    assert _extract_json('```json\n{"a": 2}\n```') == {"a": 2}


def test_extract_json_embedded_in_prose():
    assert _extract_json('Here you go: {"a": 3} hope that helps') == {"a": 3}


def test_extract_json_invalid_raises():
    with pytest.raises(Exception):
        _extract_json("no json here")


def test_prompt_templates_load():
    assert "STRICT JSON" in load_prompt("v1_insight.txt")
    p = render_insight("prospect ctx", "pb", "roll", "Rep: hi")
    assert "prospect ctx" in p and "Rep: hi" in p
    s = render_summary("prospect ctx", "Rep: hi")
    assert "prospect ctx" in s


def test_get_provider_defaults_to_mock():
    assert isinstance(ai_svc.get_provider(), ai_svc.MockProvider)


@pytest.mark.asyncio
async def test_mock_provider_json_shape():
    p = ai_svc.MockProvider()
    r = await p.complete_json("price is too high", timeout=5, max_retries=1)
    assert r.data["objection"] == "price"
    assert r.data["sentiment"] in ("positive", "neutral", "negative")
    assert isinstance(r.tokens, int) and r.tokens > 0


@pytest.mark.asyncio
async def test_mock_provider_summary_shape():
    p = ai_svc.MockProvider()
    r = await p.complete_text("summarize", timeout=5, max_retries=1)
    assert "summary" in r.data and "key_objections" in r.data


@pytest.mark.asyncio
async def test_with_retries_recovers_from_timeout():
    calls = {"n": 0}

    async def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise httpx.TimeoutException("boom")
        return "ok"

    r = await ai_svc._with_retries(flaky, timeout=5, max_retries=3)
    assert r == "ok"
    assert calls["n"] == 3


@pytest.mark.asyncio
async def test_with_retries_gives_up():
    async def always_timeout():
        raise httpx.TimeoutException("boom")

    with pytest.raises(httpx.TimeoutException):
        await ai_svc._with_retries(always_timeout, timeout=5, max_retries=2)
