# Cold Call Copilot — Requirements

## Overview
A full-stack web app that assists sales reps during cold calls with real-time
AI insights: live transcript, objection detection, suggested responses, talking
points, sentiment, and post-call summaries.

## Functional Requirements

### FR-1 Authentication
- Email/password sign up, log in, log out via Supabase Auth (JWT).
- Protected frontend routes; backend verifies JWT on every request.
- Dev mode: `AUTH_MODE=dev` allows local testing without Supabase keys.

### FR-2 Prospect Management
- CRUD for prospects: name, company, role, phone, email, notes.
- Status lifecycle: new → contacted → follow-up → closed.

### FR-3 Live Call Session
- Start a call against a prospect (`POST /calls`).
- Browser speech-to-text (Web Speech API) with a speaker toggle (Rep / Prospect).
- Transcript segments appended to backend (`POST /calls/{id}/transcript`).
- Debounced insight requests stream AI results:
  - detected intent/objection category
  - 2–3 suggested responses
  - one talking point / next question
  - sentiment (positive / neutral / negative)
- End call (`PATCH /calls/{id}/end`) → generate summary.

### FR-4 Post-Call Summary
- AI-generated summary, key objections, outcome, next steps,
  follow-up email draft. Editable and persisted (`call_summaries`).

### FR-5 History & Analytics
- Call list with filters (prospect, date range, sentiment).
- `/analytics/overview`: calls per day, top objections, avg sentiment,
  conversion-ish stats.

### FR-6 Scripts / Playbooks
- CRUD for pitch scripts and objection-handling notes; injected into AI prompts.

## Non-Functional Requirements
- NFR-1: Async FastAPI, connection pooling, indexed queries, cached analytics.
- NFR-2: Structured JSON logging with request-id, route, latency, AI latency, tokens.
- NFR-3: Rate limiting on AI endpoints; request timeouts; stale-request
  cancellation on the frontend.
- NFR-4: RLS on all tables; CORS restricted to configured origins.
- NFR-5: Works fully offline-ish via `AI_PROVIDER=mock`; STT abstraction allows
  Deepgram/Whisper via env var.
- NFR-6: Backend test coverage ≥ 80%; frontend unit tests + 1–2 Playwright e2e.

## Edge Cases (see docs/EDGE_CASES.md)
Mic permission denied, unsupported browser, network drop mid-call,
LLM timeout/rate-limit, empty transcript, very long calls, duplicate
submissions (idempotency), expired JWT, concurrent calls, malformed AI JSON.
