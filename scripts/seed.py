"""Seed demo data. Usage: python scripts/seed.py

Creates a demo user (dev auth), prospects, a completed call with transcript,
insights and a summary, plus playbooks. Idempotent-ish: skips if prospects exist.
"""
import asyncio
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./coldcall.db")
os.environ.setdefault("AI_PROVIDER", "mock")

from sqlalchemy import func, select  # noqa: E402

from app.db.models import (Base, Call, CallSummary, Insight, Playbook,  # noqa: E402
                           Prospect, TranscriptSegment)
from app.db.session import SessionLocal, engine  # noqa: E402
from app.services.insights import generate_insight, generate_summary, save_summary  # noqa: E402

DEMO_USER = "00000000-0000-0000-0000-000000000001"

PROSPECTS = [
    {"name": "Jane Doe", "company": "Acme Corp", "role": "VP of Sales",
     "phone": "+1-555-0101", "email": "jane@acme.com", "status": "contacted",
     "notes": "Met at SaaStr. Budget approved for Q1 tools."},
    {"name": "Mark Rivera", "company": "Globex", "role": "Head of RevOps",
     "phone": "+1-555-0102", "email": "mark@globex.com", "status": "new",
     "notes": "Gatekeeper-heavy org. Ask for RevOps lead."},
    {"name": "Priya Nair", "company": "Initech", "role": "CRO",
     "phone": "+1-555-0103", "email": "priya@initech.com", "status": "follow-up",
     "notes": "Wants pricing breakdown before demo."},
    {"name": "Tom Becker", "company": "Umbrella", "role": "Sales Director",
     "phone": "+1-555-0104", "email": "tom@umbrella.com", "status": "new",
     "notes": "Currently evaluating two competitors."},
]

SCRIPT = [
    ("rep", "Hi Jane, this is Sam calling from Acme — do you have 30 seconds?"),
    ("prospect", "Sure, go ahead."),
    ("rep", "We help sales teams cut prep time by 40%. Is that a pain point for your team?"),
    ("prospect", "Honestly our biggest issue is price — we're evaluating three vendors."),
    ("rep", "Totally fair. What does your current stack cost per rep per month?"),
    ("prospect", "Around $80. What would you charge?"),
    ("rep", "We're at $60 per rep with onboarding included — and we guarantee a pilot."),
    ("prospect", "That sounds reasonable. Send me the pricing sheet and let's do a pilot in March."),
]

PLAYBOOKS = [
    {"name": "30-second pitch", "kind": "pitch",
     "content": "We help B2B sales teams cut call prep time ~40% and surface "
                "objection handling in real time. Pilot-friendly, per-seat pricing."},
    {"name": "Price objection", "kind": "objection",
     "content": "Acknowledge → anchor on per-rep cost vs. current stack → offer "
                "a 30-day pilot with a success metric agreed upfront."},
    {"name": "Timing objection", "kind": "objection",
     "content": "Ask what has to be true before budget opens; offer a low-risk "
                "pilot that starts now and bills later."},
]


async def main() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with SessionLocal() as db:
        existing = await db.scalar(select(func.count(Prospect.id)).where(
            Prospect.user_id == DEMO_USER))
        if existing:
            print("Demo data already present — skipping.")
            return

        prospects = []
        for p in PROSPECTS:
            row = Prospect(user_id=DEMO_USER, **p)
            db.add(row)
            prospects.append(row)
        await db.flush()

        for pb in PLAYBOOKS:
            db.add(Playbook(user_id=DEMO_USER, **pb))

        # A completed call with realistic transcript + insights + summary
        call = Call(user_id=DEMO_USER, prospect_id=prospects[0].id,
                    status="ended",
                    started_at=datetime.now(timezone.utc) - timedelta(days=2),
                    ended_at=datetime.now(timezone.utc) - timedelta(days=2) + timedelta(minutes=7),
                    outcome="follow-up-scheduled")
        db.add(call)
        await db.flush()
        seq = 0
        for speaker, text in SCRIPT:
            seq += 1
            db.add(TranscriptSegment(call_id=call.id, seq=seq,
                                     speaker=speaker, text=text))
        await db.commit()

        # Generate a few insights along the way (mock provider)
        await db.refresh(call)
        for _ in range(3):
            await generate_insight(db, call, DEMO_USER)
        summ = await generate_summary(db, call, DEMO_USER)
        await save_summary(db, call, summ)
        prospects[0].status = "follow-up"
        await db.commit()
        print(f"Seeded {len(prospects)} prospects, 1 call, {len(PLAYBOOKS)} playbooks.")
        print("Demo user id:", DEMO_USER, "(login: demo@coldcall.local / dev-password)")


if __name__ == "__main__":
    asyncio.run(main())
