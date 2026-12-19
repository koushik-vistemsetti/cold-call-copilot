import json
import logging
import time
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import check_idempotency, pagination, replay_or_none, store_idempotency
from app.core.config import settings
from app.core.rate_limit import rate_limit_ai
from app.core.security import get_current_user
from app.db.models import Call, CallSummary, Insight, Prospect, TranscriptSegment
from app.db.session import get_db
from app.schemas.calls import (CallCreate, CallEnd, CallOut, InsightOut,
                               InsightRequest, SummaryOut, SummaryUpdate,
                               TranscriptSegmentIn, TranscriptSegmentOut)
from app.services import analytics
from app.services.insights import generate_insight, generate_summary, save_summary

log = logging.getLogger("app.calls")
router = APIRouter(prefix="/calls", tags=["calls"])


def _duration(call: Call) -> int:
    end = call.ended_at or datetime.now(timezone.utc)
    started = call.started_at
    if started.tzinfo is None:
        started = started.replace(tzinfo=timezone.utc)
    if end.tzinfo is None:
        end = end.replace(tzinfo=timezone.utc)
    return max(0, int((end - started).total_seconds()))


def _call_out(call: Call) -> CallOut:
    out = CallOut.model_validate(call)
    out.duration_seconds = _duration(call)
    if call.prospect:
        from app.schemas.prospects import ProspectOut
        out.prospect = ProspectOut.model_validate(call.prospect)
    return out


async def _get_owned_call(db: AsyncSession, call_id: str, user_id: str,
                          eager: bool = False) -> Call:
    stmt = select(Call).where(Call.id == call_id, Call.user_id == user_id)
    stmt = stmt.options(selectinload(Call.prospect))
    if eager:
        stmt = stmt.options(selectinload(Call.segments),
                            selectinload(Call.summary))
    call = (await db.execute(stmt)).scalar_one_or_none()
    if not call:
        raise HTTPException(status_code=404, detail="Call not found")
    return call


@router.post("", response_model=CallOut, status_code=201)
async def start_call(body: CallCreate, request: Request,
                     idempotency: dict | None = Depends(check_idempotency),
                     db: AsyncSession = Depends(get_db),
                     user: dict = Depends(get_current_user),
                     idempotency_key: str | None = Header(default=None, alias="Idempotency-Key")):
    replay = replay_or_none(idempotency)
    if replay:
        return replay

    prospect = await db.get(Prospect, body.prospect_id)
    if not prospect or prospect.user_id != user["id"]:
        raise HTTPException(status_code=404, detail="Prospect not found")

    # One active call per user at a time.
    active = await db.scalar(select(Call.id).where(
        Call.user_id == user["id"], Call.status == "active").limit(1))
    if active:
        raise HTTPException(status_code=409, detail="You already have an active call")

    call = Call(user_id=user["id"], prospect_id=body.prospect_id)
    db.add(call)
    await db.commit()
    call.prospect = prospect
    out = _call_out(call)
    await store_idempotency(db, request, idempotency_key, user["id"],
                            201, out.model_dump(mode="json"))
    return out


@router.get("", response_model=dict)
async def list_calls(prospect_id: str | None = Query(default=None),
                     status: str | None = Query(default=None, pattern="^(active|ended)$"),
                     pg: dict = Depends(pagination),
                     db: AsyncSession = Depends(get_db),
                     user: dict = Depends(get_current_user)):
    stmt = select(Call).where(Call.user_id == user["id"])
    count_stmt = select(func.count(Call.id)).where(Call.user_id == user["id"])
    if prospect_id:
        stmt = stmt.where(Call.prospect_id == prospect_id)
        count_stmt = count_stmt.where(Call.prospect_id == prospect_id)
    if status:
        stmt = stmt.where(Call.status == status)
        count_stmt = count_stmt.where(Call.status == status)
    total = await db.scalar(count_stmt) or 0
    calls = (await db.execute(
        stmt.options(selectinload(Call.prospect))
        .order_by(Call.started_at.desc())
        .offset(pg["offset"]).limit(pg["page_size"]))).scalars().all()
    return {"items": [_call_out(c).model_dump(mode="json") for c in calls],
            "total": total, "page": pg["page"], "page_size": pg["page_size"]}


@router.get("/{call_id}", response_model=CallOut)
async def get_call(call_id: str,
                   db: AsyncSession = Depends(get_db),
                   user: dict = Depends(get_current_user)):
    call = await _get_owned_call(db, call_id, user["id"], eager=True)
    return _call_out(call)


@router.patch("/{call_id}/end", response_model=CallOut)
async def end_call(call_id: str, body: CallEnd | None = None,
                   db: AsyncSession = Depends(get_db),
                   user: dict = Depends(get_current_user)):
    call = await _get_owned_call(db, call_id, user["id"])
    if call.status == "ended":
        return _call_out(call)
    call.status = "ended"
    call.ended_at = datetime.now(timezone.utc)
    if body and body.outcome:
        call.outcome = body.outcome
    await db.commit()
    analytics.invalidate(user["id"])
    return _call_out(call)


@router.post("/{call_id}/transcript", response_model=TranscriptSegmentOut, status_code=201)
async def append_segment(call_id: str, body: TranscriptSegmentIn,
                         request: Request,
                         idempotency: dict | None = Depends(check_idempotency),
                         db: AsyncSession = Depends(get_db),
                         user: dict = Depends(get_current_user),
                         idempotency_key: str | None = Header(default=None, alias="Idempotency-Key")):
    replay = replay_or_none(idempotency)
    if replay:
        return replay
    # Body-level idempotency key (header takes precedence, handled by dependency)
    if not idempotency_key and body.idempotency_key:
        from app.db.models import IdempotencyKey
        from app.api.deps import _hash
        row = await db.get(IdempotencyKey, body.idempotency_key)
        raw = (await request.body()).decode()
        if row and row.request_hash == _hash(raw):
            from fastapi.responses import JSONResponse
            return JSONResponse(status_code=row.status_code, content=row.response_json)

    call = await _get_owned_call(db, call_id, user["id"])
    if call.status != "active":
        raise HTTPException(status_code=409, detail="Call has ended")

    last_seq = await db.scalar(select(func.max(TranscriptSegment.seq)).where(
        TranscriptSegment.call_id == call.id)) or 0
    seg = TranscriptSegment(call_id=call.id, seq=last_seq + 1,
                            speaker=body.speaker, text=body.text.strip())
    db.add(seg)
    await db.commit()
    await db.refresh(seg)
    out = TranscriptSegmentOut.model_validate(seg)
    key = idempotency_key or body.idempotency_key
    await store_idempotency(db, request, key, user["id"], 201,
                            out.model_dump(mode="json"))
    return out


@router.get("/{call_id}/transcript", response_model=list[TranscriptSegmentOut])
async def get_transcript(call_id: str,
                         db: AsyncSession = Depends(get_db),
                         user: dict = Depends(get_current_user)):
    await _get_owned_call(db, call_id, user["id"])
    segs = (await db.execute(
        select(TranscriptSegment).where(TranscriptSegment.call_id == call_id)
        .order_by(TranscriptSegment.seq))).scalars().all()
    return [TranscriptSegmentOut.model_validate(s) for s in segs]


@router.post("/{call_id}/insights", response_model=InsightOut)
async def get_insight(call_id: str, body: InsightRequest | None = None,
                      request: Request = None,
                      db: AsyncSession = Depends(get_db),
                      user: dict = Depends(get_current_user)):
    rate_limit_ai(request, user["id"], settings.ai_rate_limit_per_minute)
    call = await _get_owned_call(db, call_id, user["id"])
    out, _ = await generate_insight(db, call, user["id"],
                                    window=(body.window if body else 0))
    return out


@router.post("/{call_id}/insights/stream")
async def stream_insight(call_id: str, body: InsightRequest | None = None,
                         request: Request = None,
                         db: AsyncSession = Depends(get_db),
                         user: dict = Depends(get_current_user)):
    """SSE stream: emits one `insight` event then `done`."""
    rate_limit_ai(request, user["id"], settings.ai_rate_limit_per_minute)
    call = await _get_owned_call(db, call_id, user["id"])

    async def event_gen():
        try:
            out, _ = await generate_insight(db, call, user["id"],
                                            window=(body.window if body else 0))
            payload = {"type": "insight", **out.model_dump(mode="json")}
            yield f"event: insight\ndata: {json.dumps(payload)}\n\n"
            yield "event: done\ndata: {}\n\n"
        except Exception as e:
            log.warning("insight stream failed", extra={"error": str(e)[:200]})
            yield f"event: error\ndata: {json.dumps({'message': 'Insight generation failed'})}\n\n"

    return StreamingResponse(event_gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache",
                                      "X-Accel-Buffering": "no"})


@router.post("/{call_id}/summary", response_model=SummaryOut)
async def create_summary(call_id: str,
                         db: AsyncSession = Depends(get_db),
                         user: dict = Depends(get_current_user)):
    call = await _get_owned_call(db, call_id, user["id"], eager=True)
    out = await generate_summary(db, call, user["id"])
    saved = await save_summary(db, call, out)
    analytics.invalidate(user["id"])
    return saved


@router.get("/{call_id}/summary", response_model=SummaryOut)
async def get_summary(call_id: str,
                      db: AsyncSession = Depends(get_db),
                      user: dict = Depends(get_current_user)):
    call = await _get_owned_call(db, call_id, user["id"], eager=True)
    if call.summary:
        return SummaryOut.model_validate(call.summary)
    return SummaryOut(call_id=call.id)


@router.put("/{call_id}/summary", response_model=SummaryOut)
async def update_summary(call_id: str, body: SummaryUpdate,
                         db: AsyncSession = Depends(get_db),
                         user: dict = Depends(get_current_user)):
    call = await _get_owned_call(db, call_id, user["id"])
    existing = await db.scalar(select(CallSummary).where(CallSummary.call_id == call.id))
    if existing is None:
        existing = CallSummary(call_id=call.id)
        db.add(existing)
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(existing, k, v)
    await db.commit()
    await db.refresh(existing)
    analytics.invalidate(user["id"])
    return SummaryOut.model_validate(existing)
