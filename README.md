# Cold Call Copilot

Real-time AI copilot for cold calls: live transcript, objection detection,
suggested responses, talking points, sentiment — plus post-call summaries and
an analytics dashboard.

## Architecture

```
React + Vite SPA ──REST/SSE──▶ FastAPI ──▶ Postgres (Supabase/local)
        │                        │
   Web Speech API           AI provider layer
   (STT abstraction)        mock | Anthropic | OpenAI
```

See `docs/ARCHITECTURE.md` (Mermaid diagram), `docs/API.md`,
`docs/DECISIONS.md`.

## Quick start (local dev)

Prereqs: Node 22+, Python 3.12+.

```bash
# 1. Backend
cd backend
pip install -r requirements.txt
cp ../.env.example .env        # defaults work: SQLite + AI_PROVIDER=mock + AUTH_MODE=dev
uvicorn app.main:app --reload --port 8000

# 2. Frontend (new terminal)
cd frontend
npm install
npm run dev                    # http://localhost:5173 (proxies /api → :8000)
```

Sign in with **any email** (dev auth). Seed demo data:

```bash
cd backend && python ../scripts/seed.py
# demo user: demo@coldcall.local
```

## Docker (full stack)

```bash
docker compose up --build
# frontend http://localhost:5173 · backend http://localhost:8000/docs
```

Uses local Postgres; `AI_PROVIDER=mock` by default — set `ANTHROPIC_API_KEY`
or `OPENAI_API_KEY` and `AI_PROVIDER` in `.env` for real AI.

## Environment variables

See `.env.example`. Key ones:

| Var | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | sqlite dev | Postgres URL in prod (`postgresql+asyncpg://…`) |
| `AUTH_MODE` | `dev` | `supabase` for production JWT verification |
| `AI_PROVIDER` | `mock` | `mock` \| `anthropic` \| `openai` |
| `CORS_ORIGINS` | localhost:5173 | comma-separated allowed origins |
| `AI_RATE_LIMIT_PER_MINUTE` | 30 | per-user AI endpoint limit |
| `VITE_API_URL` | — | frontend → backend base URL |

## Demo script

1. Sign in → Dashboard shows seeded stats.
2. Prospects → open Jane Doe → **Call** → Start call.
3. Click **Start mic** (or type manually). Say/type: *"Your price is too
   high, we already use a competitor."*
4. Watch the right panel: objection `competitor`, suggested responses,
   talking point, sentiment — updating live.
5. **End call** → call detail page → **Generate summary** → edit fields,
   save. Dashboard analytics reflect the new call.

## Testing

```bash
cd backend && python -m pytest --cov=app        # ≥80% coverage gate
cd frontend && npm test                          # vitest unit tests
cd frontend && npx playwright install && npm run e2e   # e2e (needs backend on :8000)
```

## Benchmark

```bash
python scripts/benchmark.py --n 50    # p50/p95 latency report → docs/PERFORMANCE.md
```

## Project layout

```
frontend/   React + Vite + TS + Tailwind
backend/    FastAPI app, tests, SQL migrations
scripts/    seed.py, benchmark.py
docs/       requirements, architecture, API, tests, deploy, edge cases, perf
.github/    CI + deploy workflows, PR/issue templates
```

## Deployment

See `docs/DEPLOYMENT.md`. Branches: `main` (prod), `staging`, `develop`,
`feature/*`. Conventional Commits enforced by convention; PR template included.

## Screenshots

<!-- TODO: add screenshots -->
- `docs/screenshots/login.png`
- `docs/screenshots/live-call.png`
- `docs/screenshots/dashboard.png`

## Known limitations

- Speaker diarization is manual (Rep/Prospect toggle); auto-diarization is a
  future enhancement.
- Deepgram/Whisper STT providers are interface-ready but only Web Speech is
  fully wired.
- Rate limiter is in-process (per-instance); use Redis for multi-instance prod.
- Analytics cache is in-process; fine for single instance.
