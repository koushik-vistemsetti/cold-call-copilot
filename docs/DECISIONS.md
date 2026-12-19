# Decisions Log

Ambiguities encountered and the choices made (newest last).

## D1 — Database when Supabase credentials are absent
**Decision:** `DATABASE_URL` supports any Postgres. In `docker-compose` a local
Postgres service is provided; when `SUPABASE_URL`/keys are missing the backend
falls back to local Postgres and `AUTH_MODE=dev` issues a deterministic dev JWT.
RLS policies are still shipped for real Supabase deployments. This lets the app
run end-to-end without cloud credentials while remaining Supabase-compatible.

## D2 — STT provider
**Decision:** Browser Web Speech API is the default provider behind a
`SpeechProvider` interface; `STT_PROVIDER=deepgram|whisper` switches to a
streaming HTTP provider (stubbed client with the same interface, env-configured).
Speaker labels (Rep/Prospect) come from a manual toggle; auto diarization is a
future enhancement.

## D3 — Insights transport
**Decision:** Primary path is `POST /calls/{id}/insights/stream` (SSE) plus a
non-streaming `POST /calls/{id}/insights` that returns the same payload
synchronously. Frontend prefers SSE, falls back to POST on failure.

## D4 — LLM provider default
**Decision:** `AI_PROVIDER=mock` default for dev/test; `anthropic` and `openai`
implemented behind one `AIProvider.complete_json()` interface.

## D5 — Idempotency
**Decision:** `Idempotency-Key` header accepted on POST /calls, /transcript,
/summary; stored in a `idempotency_keys` table with request hash — repeats return
the stored response.

## D6 — Branching
`main` = production, `staging`, `develop`, `feature/*`. Work happens on
`develop`; releases merge `develop → staging → main`.
