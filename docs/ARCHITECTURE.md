# Architecture

```mermaid
flowchart LR
    subgraph Browser
        UI[React + Vite SPA]
        STT[Web Speech API / STT abstraction]
    end
    subgraph Backend[FastAPI]
        API[REST /api/v1]
        SSE[SSE streaming]
        AI[AI service layer]
        PM[Prompt manager]
        MW[Auth/JWT + rate limit + timing middleware]
    end
    DB[(PostgreSQL\nSupabase / local)]
    LLM[(Anthropic / OpenAI / mock)]

    UI -->|REST + JWT| API
    UI -->|EventSource/SSE| SSE
    STT -->|transcript segments| UI
    API --> MW --> DB
    SSE --> AI
    AI --> PM
    AI --> LLM
```

## Components

- **frontend/** — React + Vite + TS + Tailwind. Pages: Login, Dashboard,
  Prospects, LiveCall, CallDetail, Playbooks, Settings. Auth via Supabase JS
  (`@supabase/supabase-js`) storing JWT in localStorage; API client attaches
  `Authorization: Bearer`.
- **backend/app** — FastAPI app.
  - `api/` — versioned routers (`/api/v1/...`).
  - `core/` — config, logging, middleware, security (JWT verify), rate limiter.
  - `db/` — SQLAlchemy engine/session (async), models.
  - `schemas/` — Pydantic request/response models; consistent error envelope.
  - `services/` — business logic: prospects, calls, insights, analytics.
  - `prompts/` — versioned prompt templates (v1).
- **AI layer** — provider-agnostic `AIProvider` protocol with `AnthropicProvider`,
  `OpenAIProvider`, `MockProvider` selected by `AI_PROVIDER`. Insights return
  strict JSON validated by Pydantic; one retry on malformed JSON, then fallback.
- **Realtime** — SSE endpoint `POST /calls/{id}/insights/stream` emits
  `insight` / `error` / `done` events. Frontend uses `EventSource`-like fetch
  stream with AbortController for stale-request cancellation.
- **Database** — Supabase Postgres (or local Postgres in docker-compose).
  Tables: prospects, calls, transcript_segments, insights, call_summaries,
  playbooks, users mirror. Migrations in `backend/migrations/`; RLS policies
  included; `scripts/seed.py` seeds demo data.

## Key decisions
See docs/DECISIONS.md — notably local-Postgres fallback when Supabase env vars
are absent, so `docker-compose up` works out of the box.
