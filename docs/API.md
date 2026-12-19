# API Reference — /api/v1

All endpoints require `Authorization: Bearer <jwt>` except `/health`, `/ready`,
`/auth/verify`, `/auth/dev-login`.

Error envelope: `{ "error": { "code": string, "message": string, "details": any } }`
Codes: `unauthorized`, `forbidden`, `not_found`, `conflict`, `validation`,
`rate_limited`, `internal`.

List endpoints are paginated: `?page=1&page_size=20` →
`{ items, total, page, page_size }`.

## Auth
| Method | Path | Description |
|---|---|---|
| POST | /auth/verify | Verify a JWT → `{user_id, email}` |
| POST | /auth/dev-login | Dev-mode token issuance (AUTH_MODE=dev) |
| GET  | /auth/me | Current user |

## Prospects
| Method | Path | Description |
|---|---|---|
| GET | /prospects | List. Filters: `status`, `q` (search) |
| POST | /prospects | Create `{name, company, role, phone, email, notes, status}` |
| GET | /prospects/{id} | Get one |
| PUT | /prospects/{id} | Partial update |
| DELETE | /prospects/{id} | Delete |

## Playbooks
Same CRUD shape at `/playbooks`. Fields: `name`, `kind` (`pitch`|`objection`),
`content`, `is_active`. Filter: `?kind=`.

## Calls
| Method | Path | Description |
|---|---|---|
| POST | /calls | Start call `{prospect_id}`. 409 if one already active. Supports `Idempotency-Key`. |
| GET | /calls | List. Filters: `prospect_id`, `status` |
| GET | /calls/{id} | Call + prospect + duration |
| PATCH | /calls/{id}/end | End call `{outcome?}` |
| POST | /calls/{id}/transcript | Append `{speaker: rep\|prospect, text}`. Supports `Idempotency-Key` header or body field. |
| GET | /calls/{id}/transcript | All segments ordered by seq |
| POST | /calls/{id}/insights | AI insight for latest window `{window?}` → `InsightOut` |
| POST | /calls/{id}/insights/stream | SSE: `event: insight` then `event: done`; `event: error` on failure |
| POST | /calls/{id}/summary | Generate AI summary → persisted `CallSummary` |
| GET | /calls/{id}/summary | Fetch stored summary |
| PUT | /calls/{id}/summary | Edit summary fields |

`InsightOut`: `{objection, suggested_responses[], talking_point, sentiment,
confidence, latency_ms, tokens}`.

## Analytics
| Method | Path | Description |
|---|---|---|
| GET | /analytics/overview | totals, sentiment distribution, objections, calls/day, conversion. Cached 60s. |

## Health
`GET /health` → `{status, env, ai_provider}` · `GET /ready` → DB check.

## Rate limits
AI endpoints (`/insights*`, `/summary`): 30 req/min/user (env
`AI_RATE_LIMIT_PER_MINUTE`) → 429 `rate_limited`.
