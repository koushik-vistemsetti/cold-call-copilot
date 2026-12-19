import asyncio
import json
import logging
import random
from dataclasses import dataclass
from typing import Protocol

import httpx

from app.core.config import settings

log = logging.getLogger("app.ai")

OBJECTIONS = ["price", "timing", "authority", "competitor", "no-need",
              "gatekeeper", "trust", "features", "not-interested", "other"]
SENTIMENTS = ["positive", "neutral", "negative"]


@dataclass
class AIResult:
    data: dict
    latency_ms: float
    tokens: int
    raw: str = ""


class AIProvider(Protocol):
    async def complete_json(self, prompt: str, *, timeout: float,
                            max_retries: int) -> AIResult: ...

    async def complete_text(self, prompt: str, *, timeout: float,
                            max_retries: int) -> AIResult: ...


def _backoff(attempt: int) -> float:
    return min(0.5 * (2 ** attempt), 8.0) + random.uniform(0, 0.25)


async def _with_retries(fn, *args, timeout: float, max_retries: int, **kwargs) -> AIResult:
    """Retry with exponential backoff on transient errors."""
    last_exc: Exception | None = None
    for attempt in range(max_retries):
        try:
            return await asyncio.wait_for(
                fn(*args, **kwargs), timeout=timeout)
        except (httpx.TimeoutException, httpx.TransportError,
                asyncio.TimeoutError) as e:
            last_exc = e
            log.warning("ai transient error", extra={"error": str(e)})
            if attempt < max_retries - 1:
                await asyncio.sleep(_backoff(attempt))
        except Exception:
            raise
    raise last_exc if last_exc else RuntimeError("AI call failed")


class MockProvider:
    """Deterministic offline provider for dev/test (AI_PROVIDER=mock)."""

    async def complete_json(self, prompt: str, *, timeout: float,
                            max_retries: int) -> AIResult:
        text = (prompt or "").lower()
        objection = None
        for kw, obj in [("price", "price"), ("cost", "price"), ("expensive", "price"),
                        ("send info", "timing"), ("later", "timing"),
                        ("not the decision", "authority"), ("boss", "authority"),
                        ("competitor", "competitor"), ("already use", "competitor"),
                        ("no need", "no-need"), ("assistant", "gatekeeper"),
                        ("don't trust", "trust"), ("feature", "features")]:
            if kw in text:
                objection = obj
                break
        negative = any(w in text for w in ["no need", "not interested", "don't call",
                                           "stop calling", "expensive"])
        positive = any(w in text for w in ["interested", "tell me more", "sounds good",
                                           "love to", "yes"])
        sentiment = "negative" if negative else ("positive" if positive else "neutral")
        data = {
            "objection": objection,
            "suggested_responses": [
                "That's a fair concern — can I ask what would make this a yes for you?",
                "I hear you. Many teams felt the same way until they saw the first results.",
                "What if we started with a small pilot so you can evaluate risk-free?",
            ][: 2 + (1 if objection else 0)],
            "talking_point": "What's the biggest challenge your team faces this quarter?",
            "sentiment": sentiment,
            "confidence": 0.72,
        }
        return AIResult(data=data, latency_ms=12.0, tokens=180, raw=json.dumps(data))

    async def complete_text(self, prompt: str, *, timeout: float,
                            max_retries: int) -> AIResult:
        data = {
            "summary": "Cold call completed. The prospect showed mild interest but raised "
                       "concerns about budget and timing.",
            "key_objections": ["budget concerns", "timing"],
            "outcome": "follow-up-scheduled",
            "next_steps": ["Send follow-up email", "Schedule demo for next week"],
            "follow_up_email": "Subject: Following up on our call\n\nHi, thanks for "
                               "taking the time to speak today...",
        }
        return AIResult(data=data, latency_ms=15.0, tokens=320, raw=json.dumps(data))


class AnthropicProvider:
    def __init__(self) -> None:
        import anthropic
        self.client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        self.model = settings.anthropic_model

    async def _call(self, prompt: str, timeout: float) -> AIResult:
        resp = await self.client.messages.create(
            model=self.model, max_tokens=1024, temperature=0.3,
            messages=[{"role": "user", "content": prompt}])
        text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
        return AIResult(data={}, latency_ms=0, tokens=resp.usage.input_tokens + resp.usage.output_tokens,
                        raw=text)

    async def complete_json(self, prompt: str, *, timeout: float,
                            max_retries: int) -> AIResult:
        r = await _with_retries(self._call, prompt, timeout=timeout, max_retries=max_retries)
        return AIResult(data=json.loads(r.raw), latency_ms=0, tokens=r.tokens, raw=r.raw)

    async def complete_text(self, prompt: str, *, timeout: float,
                            max_retries: int) -> AIResult:
        return await self.complete_json(prompt, timeout=timeout, max_retries=max_retries)


class OpenAIProvider:
    def __init__(self) -> None:
        import openai
        self.client = openai.AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model

    async def _call(self, prompt: str, timeout: float) -> AIResult:
        resp = await self.client.chat.completions.create(
            model=self.model, temperature=0.3, max_tokens=1024,
            response_format={"type": "json_object"},
            messages=[{"role": "user", "content": prompt}])
        text = resp.choices[0].message.content or "{}"
        return AIResult(data={}, latency_ms=0,
                        tokens=resp.usage.total_tokens if resp.usage else 0, raw=text)

    async def complete_json(self, prompt: str, *, timeout: float,
                            max_retries: int) -> AIResult:
        r = await _with_retries(self._call, prompt, timeout=timeout, max_retries=max_retries)
        return AIResult(data=json.loads(r.raw), latency_ms=0, tokens=r.tokens, raw=r.raw)

    async def complete_text(self, prompt: str, *, timeout: float,
                            max_retries: int) -> AIResult:
        return await self.complete_json(prompt, timeout=timeout, max_retries=max_retries)


def get_provider() -> AIProvider:
    if settings.ai_provider == "anthropic" and settings.anthropic_api_key:
        return AnthropicProvider()
    if settings.ai_provider == "openai" and settings.openai_api_key:
        return OpenAIProvider()
    if settings.ai_provider in ("anthropic", "openai"):
        log.warning("ai provider %s missing key — falling back to mock",
                    settings.ai_provider)
    return MockProvider()
