# Test Plan

## Backend — pytest (`cd backend && python -m pytest`)
Coverage target ≥ 80% (`backend/pytest.ini` → `fail_under = 80`).

| Suite | Covers |
|---|---|
| test_health_auth.py | /health, /ready, dev-login, JWT verify, 401 envelope, protected routes |
| test_prospects.py | CRUD, ownership isolation, validation envelope, pagination, search/filter |
| test_calls.py | full call flow (start→transcript→insight→SSE→end→summary→edit), concurrent-call 409, empty-transcript fallback, call isolation, idempotent transcript, list filters |
| test_playbooks_analytics.py | playbook CRUD + kind filter, analytics overview shape & objection aggregation |

Run with coverage: `python -m pytest --cov=app --cov-report=term-missing`

## Frontend — Vitest + Testing Library (`cd frontend && npm test`)
- `src/lib/api.test.ts` — auth header, JSON parsing, error envelope, 401 session
  clear, idempotency header.
- `src/components/InsightCard.test.tsx` — empty/loading/populated states.

## E2E — Playwright (`cd frontend && npx playwright install && npm run e2e`)
Requires backend on :8000 (`AUTH_MODE=dev`, `AI_PROVIDER=mock`) and Vite dev
server (auto-started by playwright.config webServer).
1. `login → add prospect → appears in list`
2. `live call: manual transcript produces AI insight` — covers STT fallback,
   insight streaming, end call → call detail.

## Manual smoke
1. `docker-compose up` → open http://localhost:5173, sign in with any email.
2. Add prospect → Start call → type transcript → watch insights → End call →
   generate summary → check Dashboard analytics.
