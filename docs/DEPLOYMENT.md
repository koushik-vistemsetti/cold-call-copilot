# Deployment

## Environments
- **dev** — local (`docker-compose up` or `npm run dev` + `uvicorn`).
- **staging** — `staging` branch → auto-deploy via `.github/workflows/deploy-staging.yml`.
- **production** — `main` branch → `deploy-production.yml`, gated on staging
  success + GitHub `production` environment manual approval.

## Backend (Render / Railway)
1. Create service from repo, root dir `backend`, build `pip install -r requirements.txt`,
   start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
2. Provision Postgres (Render/Railway/Supabase) and set `DATABASE_URL` to
   `postgresql+asyncpg://...`.
3. Set env vars (see `.env.example`): `AUTH_MODE=supabase`, `SUPABASE_URL`,
   `SUPABASE_JWT_SECRET` (or anon key flow), `JWT_SECRET`, `CORS_ORIGINS`,
   `AI_PROVIDER` + provider key, `AI_RATE_LIMIT_PER_MINUTE`.
4. Apply migrations: `psql $DATABASE_URL -f migrations/001_init.sql` then
   `002_rls.sql` (Supabase only — RLS references `auth.uid()`).

## Frontend (Vercel / Netlify)
1. Root dir `frontend`, build `npm run build`, output `dist`.
2. Set `VITE_API_URL` to the backend URL, `VITE_AUTH_MODE=supabase`,
   `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, `VITE_STT_PROVIDER`.
3. SPA fallback rewrite: `/* → /index.html` (Netlify `_redirects` or Vercel
   `vercel.json`; nginx.conf already handles it in Docker).

## Docker (self-host / staging)
```
cp .env.example .env   # fill in values
docker compose up --build
```
- Postgres on :5432, backend :8000, frontend :5173 (nginx :80 inside container).
- Backend image: `backend/Dockerfile`; frontend: `frontend/Dockerfile`.

## Migrations & seeds
- Migrations are plain SQL in `backend/migrations/` (001 schema, 002 RLS).
- SQLAlchemy `create_all` also runs at startup for dev convenience.
- Seed: `python scripts/seed.py` (demo user + prospects + sample call).

## CI/CD secrets required
`STAGING_DEPLOY_HOOK`, `STAGING_FRONTEND_HOOK`, `PROD_DEPLOY_HOOK`,
`PROD_FRONTEND_HOOK` — deploy-hook URLs from Render/Railway/Vercel/Netlify.
