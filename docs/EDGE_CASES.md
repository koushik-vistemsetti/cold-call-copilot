# Edge Cases & Mitigations

Each edge case below is handled in code and covered by tests where noted.

## 1. Mic permission denied
- `useSpeech` maps `not-allowed`/`service-not-allowed` → `denied` status.
- UI shows an amber banner and keeps manual transcript entry enabled.
- Test: frontend unit coverage of status mapping; manual-entry path exercised
  in Playwright e2e (`manual transcript entry`).

## 2. Unsupported browser
- `getSR()` returns null when `SpeechRecognition`/`webkitSpeechRecognition`
  is absent → status `unsupported`, manual entry remains.

## 3. Network drop mid-call with reconnect + buffered transcript
- `appendSegment` writes an optimistic local segment, then POSTs with an
  `Idempotency-Key`. On failure the segment is pushed to `pendingRef`.
- A 5s interval + `online` event flush replays the buffer in order.
- Backend idempotency guarantees no duplicates on retry.

## 4. LLM timeout / rate limit
- Provider layer retries transient errors (timeout, transport) with
  exponential backoff + jitter (`AI_MAX_RETRIES`, `AI_TIMEOUT_SECONDS`).
- Insights endpoint rate-limits per user → 429 `rate_limited`.
- Frontend shows a non-blocking warning and keeps the last good insight.

## 5. Invalid or empty transcript
- `generate_insight` short-circuits on empty/whitespace windows → generic
  fallback `InsightOut` with `confidence=0.1`, no LLM call.
- Test: `test_empty_transcript_insight_fallback`.

## 6. Very long calls (rolling summarization)
- Insight context window is bounded (`INSIGHT_CONTEXT_SEGMENTS`, default 12)
  plus a rolling summary derived from prior insights — constant token cost
  regardless of call length.

## 7. Duplicate submissions (idempotency)
- `Idempotency-Key` header (or body field on transcript) stores
  `(key, user, request_hash, response)`; replays return the stored response;
  hash mismatch → 409.
- Test: `test_idempotent_transcript`.

## 8. Expired JWT
- Backend `verify_token` raises 401 `unauthorized`; frontend api client clears
  the session and redirects to `/login`.
- Test: `test_verify_rejects_bad_token`.

## 9. Concurrent calls by same user
- `POST /calls` returns 409 `conflict` if an active call exists.
- Test: `test_concurrent_call_rejected`.

## 10. Malformed AI JSON
- `_extract_json` strips markdown fences and extracts the first `{...}` block;
  Pydantic `InsightOut` validates strictly; one retry, then `GENERIC_FALLBACK`.
- `AI_PROVIDER=mock` always returns valid JSON; Anthropic/OpenAI providers
  surface `json.loads` failures into the same retry path.
