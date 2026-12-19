import json
import logging
import time
from typing import Any

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import Call, Insight, Playbook, Prospect, TranscriptSegment
from app.prompts import render_insight, render_summary
from app.schemas.calls import InsightOut, SummaryOut
from app.services.ai import AIProvider, get_provider

log = logging.getLogger("app.insights")

SENTIMENT_SCORE = {"positive": 1.0, "neutral": 0.0, "negative": -1.0}

GENERIC_FALLBACK = InsightOut(
    objection=None,
    suggested_responses=[
        "Can you tell me more about what you're looking to solve?",
        "What does your current process look like for this?",
    ],
    talking_point="What's the biggest priority on your plate right now?",
    sentiment="neutral",
    confidence=0.2,
)


def _parse_transcript_window(segments: list[TranscriptSegment]) -> str:
    lines = []
    for s in segments:
        who = "Rep" if s.speaker == "rep" else "Prospect"
        lines.append(f"{who}: {s.text}")
    return "\n".join(lines)


async def _prospect_context(db: AsyncSession, call: Call) -> str:
    prospect = await db.get(Prospect, call.prospect_id)
    if not prospect:
        return "(unknown prospect)"
    return (f"{prospect.name}, {prospect.role} at {prospect.company}. "
            f"Notes: {prospect.notes[:300]}")


async def _playbook_context(db: AsyncSession, user_id: str) -> str:
    rows = (await db.execute(
        select(Playbook).where(Playbook.user_id == user_id,
                               Playbook.is_active.is_(True))
        .order_by(Playbook.created_at.desc()).limit(5))).scalars().all()
    return "\n".join(f"- [{p.kind}] {p.name}: {p.content[:400]}" for p in rows)


async def _rolling_summary(db: AsyncSession, call: Call) -> str:
    """Compact summary of segments outside the current insight window."""
    total = await db.scalar(select(TranscriptSegment).where(
        TranscriptSegment.call_id == call.id).order_by(TranscriptSegment.seq.desc()).limit(1))
    # Simple heuristic: concatenate objection types seen so far.
    prior = (await db.execute(
        select(Insight).where(Insight.call_id == call.id)
        .order_by(Insight.created_at.desc()).limit(5))).scalars().all()
    if not prior:
        return "(none yet)"
    parts = [f"objection={i.objection or 'none'}, sentiment={i.sentiment}"
             for i in reversed(prior)]
    return " | ".join(parts)


def _extract_json(raw: str) -> dict:
    """Tolerate markdown fences / surrounding prose around JSON."""
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.lower().startswith("json"):
            raw = raw[4:]
        raw = raw.strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        start, end = raw.find("{"), raw.rfind("}")
        if start != -1 and end > start:
            return json.loads(raw[start:end + 1])
        raise


async def generate_insight(db: AsyncSession, call: Call, user_id: str,
                           window: int = 0,
                           provider: AIProvider | None = None) -> tuple[InsightOut, Insight]:
    provider = provider or get_provider()
    n = window or settings.insight_context_segments

    segments = (await db.execute(
        select(TranscriptSegment).where(TranscriptSegment.call_id == call.id)
        .order_by(TranscriptSegment.seq.desc()).limit(n))).scalars().all()
    segments = list(reversed(segments))

    if not segments or not any(s.text.strip() for s in segments):
        # Empty/invalid transcript → generic fallback, no LLM call.
        insight = Insight(call_id=call.id, window_start_seq=0, window_end_seq=0,
                          objection=None, suggested_responses=GENERIC_FALLBACK.suggested_responses,
                          talking_point=GENERIC_FALLBACK.talking_point,
                          sentiment="neutral", confidence=0.1, latency_ms=0, tokens=0)
        db.add(insight)
        await db.commit()
        return GENERIC_FALLBACK, insight

    prospect_ctx = await _prospect_context(db, call)
    playbook_ctx = await _playbook_context(db, user_id)
    rolling = await _rolling_summary(db, call)
    transcript = _parse_transcript_window(segments)

    prompt = render_insight(prospect_ctx, playbook_ctx, rolling, transcript)

    start = time.perf_counter()
    tokens = 0
    data: dict | None = None
    last_exc: Exception | None = None
    for attempt in range(2):  # initial + one retry on invalid JSON
        try:
            result = await provider.complete_json(
                prompt, timeout=settings.ai_timeout_seconds,
                max_retries=settings.ai_max_retries)
            tokens += result.tokens
            data = _extract_json(result.raw) if isinstance(result.data, dict) and not result.data else result.data
            if not isinstance(data, dict):
                data = _extract_json(result.raw)
            InsightOut.model_validate(data)  # strict validation
            break
        except (json.JSONDecodeError, ValidationError, KeyError) as e:
            last_exc = e
            log.warning("invalid AI JSON, retrying" if attempt == 0 else "AI JSON invalid after retry",
                        extra={"error": str(e)[:200]})
            data = None
        except Exception as e:
            last_exc = e
            log.warning("AI provider error", extra={"error": str(e)[:200]})
            break
    latency_ms = (time.perf_counter() - start) * 1000

    if data is None:
        out = GENERIC_FALLBACK.model_copy(update={"latency_ms": latency_ms, "tokens": tokens})
        insight = Insight(call_id=call.id,
                          window_start_seq=segments[0].seq, window_end_seq=segments[-1].seq,
                          objection=None,
                          suggested_responses=out.suggested_responses,
                          talking_point=out.talking_point,
                          sentiment="neutral", confidence=0.1,
                          latency_ms=latency_ms, tokens=tokens)
        db.add(insight)
        await db.commit()
        return out, insight

    out = InsightOut.model_validate(data)
    out.latency_ms = latency_ms
    out.tokens = tokens
    insight = Insight(call_id=call.id,
                      window_start_seq=segments[0].seq, window_end_seq=segments[-1].seq,
                      objection=out.objection,
                      suggested_responses=out.suggested_responses,
                      talking_point=out.talking_point,
                      sentiment=out.sentiment,
                      confidence=out.confidence,
                      latency_ms=latency_ms, tokens=tokens)
    db.add(insight)
    await db.commit()
    return out, insight


async def generate_summary(db: AsyncSession, call: Call, user_id: str,
                           provider: AIProvider | None = None) -> SummaryOut:
    provider = provider or get_provider()
    segments = (await db.execute(
        select(TranscriptSegment).where(TranscriptSegment.call_id == call.id)
        .order_by(TranscriptSegment.seq))).scalars().all()
    prospect_ctx = await _prospect_context(db, call)
    transcript = _parse_transcript_window(segments) or "(no transcript captured)"
    prompt = render_summary(prospect_ctx, transcript)

    start = time.perf_counter()
    data = None
    try:
        result = await provider.complete_text(
            prompt, timeout=settings.ai_timeout_seconds,
            max_retries=settings.ai_max_retries)
        data = result.data if isinstance(result.data, dict) and result.data else _extract_json(result.raw)
    except Exception as e:
        log.warning("summary generation failed", extra={"error": str(e)[:200]})

    if data is None:
        data = {
            "summary": f"Call with prospect ended. {len(segments)} transcript segments captured.",
            "key_objections": [], "outcome": "other", "next_steps": [],
            "follow_up_email": "",
        }
    out = SummaryOut(call_id=call.id, **{k: data.get(k, v) for k, v in {
        "summary": "", "key_objections": [], "outcome": "", "next_steps": [],
        "follow_up_email": ""}.items()})
    latency_ms = (time.perf_counter() - start) * 1000
    return out


async def save_summary(db: AsyncSession, call: Call, out: SummaryOut) -> SummaryOut:
    from app.db.models import CallSummary
    summary = await db.scalar(select(CallSummary).where(CallSummary.call_id == call.id))
    if summary is None:
        summary = CallSummary(call_id=call.id)
        db.add(summary)
    for f in ("summary", "key_objections", "outcome", "next_steps", "follow_up_email"):
        setattr(summary, f, getattr(out, f))
    await db.commit()
    await db.refresh(summary)
    return SummaryOut.model_validate(summary)
