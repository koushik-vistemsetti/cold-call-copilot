# Changelog

All notable changes to this project will be documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.1.0] - 2026-12-19
### Added
- Full-stack Cold Call Copilot: FastAPI backend + React/Vite/TS/Tailwind frontend.
- Auth (Supabase JWT verify + dev mode), prospect & playbook CRUD.
- Live call screen: Web Speech API STT with speaker toggle, manual entry,
  debounced SSE AI insights (objection, suggested responses, talking point,
  sentiment), offline transcript buffering.
- Post-call AI summary (editable), call history, analytics dashboard.
- AI provider layer: mock / Anthropic / OpenAI with JSON validation,
  retry + backoff, rate limiting, versioned prompts.
- Idempotency keys, structured JSON logging, request timing, benchmark script.
- Postgres schema + RLS migrations, seed script, docker-compose.
- CI (lint/typecheck/tests/build + audits), staging & gated production deploys.
- Docs: REQUIREMENTS, ARCHITECTURE (mermaid), API, TEST_PLAN, DEPLOYMENT,
  EDGE_CASES, PERFORMANCE, DECISIONS.
