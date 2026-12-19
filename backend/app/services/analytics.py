import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Call, Insight, Prospect
from app.schemas.analytics import OverviewOut

_cache: dict[str, tuple[float, OverviewOut]] = {}


async def get_overview(db: AsyncSession, user_id: str,
                       cache_ttl: int = 60) -> OverviewOut:
    now = time.monotonic()
    cached = _cache.get(user_id)
    if cached and now - cached[0] < cache_ttl:
        return cached[1]

    week_ago = datetime.now(timezone.utc) - timedelta(days=7)

    total_calls = await db.scalar(select(func.count(Call.id)).where(Call.user_id == user_id)) or 0
    total_prospects = await db.scalar(select(func.count(Prospect.id)).where(Prospect.user_id == user_id)) or 0
    calls_week = await db.scalar(select(func.count(Call.id)).where(
        Call.user_id == user_id, Call.started_at >= week_ago)) or 0

    sentiments = (await db.execute(
        select(Insight.sentiment, func.count(Insight.id))
        .join(Call, Insight.call_id == Call.id)
        .where(Call.user_id == user_id)
        .group_by(Insight.sentiment))).all()
    dist = {s: c for s, c in sentiments}
    total_i = sum(dist.values()) or 1
    avg = (dist.get("positive", 0) - dist.get("negative", 0)) / total_i

    objections = (await db.execute(
        select(Insight.objection, func.count(Insight.id))
        .join(Call, Insight.call_id == Call.id)
        .where(Call.user_id == user_id, Insight.objection.isnot(None))
        .group_by(Insight.objection))).all()
    obj_dist = {o: c for o, c in objections if o}

    # calls per day, last 14 days
    since = datetime.now(timezone.utc) - timedelta(days=14)
    rows = (await db.execute(
        select(Call.started_at).where(Call.user_id == user_id,
                                      Call.started_at >= since))).scalars().all()
    per_day: dict[str, int] = {}
    for ts in rows:
        d = ts.date().isoformat() if hasattr(ts, "date") else str(ts)[:10]
        per_day[d] = per_day.get(d, 0) + 1
    calls_per_day = [{"date": d, "count": per_day[d]} for d in sorted(per_day)]

    interested = await db.scalar(select(func.count(Call.id)).where(
        Call.user_id == user_id, Call.outcome.in_(["interested", "follow-up-scheduled"]))) or 0
    conversion = round(interested / total_calls, 3) if total_calls else 0.0

    out = OverviewOut(
        total_calls=total_calls, total_prospects=total_prospects,
        calls_this_week=calls_week, avg_sentiment=round(avg, 3),
        sentiment_distribution=dist, objections_by_type=obj_dist,
        calls_per_day=calls_per_day, conversion_rate=conversion)
    _cache[user_id] = (now, out)
    return out


def invalidate(user_id: str) -> None:
    _cache.pop(user_id, None)
