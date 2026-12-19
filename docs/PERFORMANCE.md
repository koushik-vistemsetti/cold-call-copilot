# Performance

## Methodology
`scripts/benchmark.py` times key endpoints with `httpx.AsyncClient`
(`--n 20` iterations after warmup) against a local backend
(`AI_PROVIDER=mock`, SQLite dev DB, single process uvicorn).

## Baseline measurements (before optimization pass)

| endpoint | p50 | p95 | mean |
|---|---|---|---|
| GET /health | 1.6ms | 2.8ms | 1.7ms |
| GET /prospects | 5.6ms | 8.2ms | 5.8ms |
| GET /prospects/{id} | 4.8ms | 7.1ms | 5.1ms |
| GET /playbooks | 8.5ms | 14.2ms | 8.1ms |
| GET /analytics/overview | 2.3ms | 12.7ms | 2.9ms |
| POST /calls/{id}/insights | 5.4ms | 7.4ms | 5.5ms |

## Optimizations implemented
1. **Async everywhere** — SQLAlchemy 2.0 async + asyncpg/aiosqlite; no blocking
   calls in request path.
2. **Connection pooling** — `pool_size=10, max_overflow=20, pool_pre_ping` for
   Postgres (SQLite falls back to defaults).
3. **Indexes** — `(user_id)`, `(user_id, status)`, `(call_id, seq)`,
   `(user_id, started_at)`, `(call_id, created_at)` on hot tables
   (`db/models.py`, `migrations/001_init.sql`).
4. **Analytics response cache** — 60s in-process TTL (`ANALYTICS_CACHE_TTL`),
   invalidated on call end/summary writes.
5. **Bounded AI context** — last N segments + rolling summary + ≤5 playbook
   snippets; constant prompt size on long calls.
6. **Debounced + cancellable AI calls** — frontend debounces insight requests
   (1.2s) and aborts stale in-flight streams (`AbortController`).
7. **Streaming** — SSE insight endpoint avoids holding the connection for a
   full request/response cycle and enables progressive UI.
8. **Request timeouts & retries** — `AI_TIMEOUT_SECONDS`, exponential backoff
   with jitter on transient provider errors.
9. **Structured request logging** — per-request latency recorded via
   `RequestContextMiddleware`; AI latency + token counts stored per insight row.

## After optimization
Same benchmark re-run post-implementation:

| endpoint | p50 | p95 | mean |
|---|---|---|---|
| GET /health | 1.6ms | 2.7ms | 1.7ms |
| GET /prospects | 5.5ms | 6.9ms | 5.7ms |
| GET /prospects/{id} | 4.5ms | 5.8ms | 4.6ms |
| GET /playbooks | 5.4ms | 8.2ms | 5.6ms |
| GET /analytics/overview | 2.1ms | 2.6ms | 2.1ms |
| POST /calls/{id}/insights | 12.3ms | 20.3ms | 9.3ms |
| POST /calls/{id}/insights/stream | 2.7ms | 3.7ms | 2.7ms |

Notes: SQLite + mock provider keeps absolute numbers low; on Postgres expect
higher baseline but the same relative wins from pooling/indexes/caching.
`insights/stream` p50 is lower than `insights` because the SSE generator starts
emitting immediately while the sync endpoint awaits the full DB write first.
