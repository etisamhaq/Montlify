# Hosting (current production)

The live app runs on a free-tier stack. For self-hosting on a VPS with Docker
and Nginx, see [DEPLOYMENT.md](DEPLOYMENT.md).

| Piece | Service | Notes |
|---|---|---|
| Frontend | **Vercel** (`montlify-frontend`) | Git-integrated; builds `frontend/` per root `vercel.json`; `main` only |
| API proxy | Vercel rewrite `/api/*` → Render | Makes the refresh cookie first-party; rewrite caching disabled |
| Backend | **Render** web service (`montlify-backend`, Oregon, free) | Native Python; auto-deploys on push to `main` |
| Database | **Supabase** Postgres (`montlify-db`, us-west-1) | Session pooler via `DATABASE_URL` |
| Media | Supabase Storage bucket `media` (S3 API) | `AWS_*` variables |
| Redis | Render Key Value (`montlify-redis`) | Cache, rate limits, broker |
| Monitoring | Sentry (errors, traces, cron monitors) + UptimeRobot (`/healthz/` every 5 min) | Optional Prometheus/Grafana setup in `monitoring/` is not running in production |
| Payments | Polar | Webhook to `/api/payments/webhook/polar/` |

## Deploy flow

1. Merge/push to `main`.
2. Render builds: `cd backend && pip install -r requirements.txt && python manage.py collectstatic --noinput`.
3. Render starts: `cd backend && python manage.py migrate --noinput && (python init_db.py || true) && gunicorn core.wsgi:application --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120`.
   `migrate` also syncs role groups.
4. Vercel builds the frontend (only for `main`).

## Production environment checklist

Backend (Render):
- `SECRET_KEY`, `DJANGO_ENV=production`, `DATABASE_URL`, `REDIS_URL`
- `GROQ_API_KEY` (+ `GROQ_API_KEY_1..`), `GROQ_MODEL`, `AGENTS_PLANNER_MODEL`
  — env values override code defaults
- `TAVILY_API_KEY` (or Brave/Serper) for real web search
- Optional: `GEMINI_API_KEY` (My Files embeddings); `GOOGLE_AGENT_CLIENT_ID` / `_SECRET` and `BACKEND_URL`
  (Google connections, see docs/AGENTS.md)
- `POLAR_*`, `RESEND_API_KEY` (+ `DEFAULT_FROM_EMAIL` on a Resend-verified domain), `GOOGLE_OAUTH_CLIENT_ID`
- `METRICS_TOKEN`, `SENTRY_DSN` (Sentry org `etisam`, project `montlify-server`; frontend uses
  `REACT_APP_SENTRY_DSN` on Vercel → `montlify-frontend`). Scheduled jobs report to Sentry Crons
  as `montlify-cron-frequent` / `montlify-cron-daily`
- `CELERY_TASK_ALWAYS_EAGER=true` (no worker on the free tier)
- `CRON_SECRET` — scheduled jobs. GitHub Actions (`.github/workflows/cron.yml`) calls
  `/api/internal/cron/frequent/` every 6 h, `/api/internal/cron/routines/` hourly at :07
  (users' scheduled routines) and `/api/internal/cron/daily/` at 02:30 UTC;
  the repo needs secrets `CRON_SECRET` (same value) and `CRON_URL` (backend base URL)
- `MFA_ENCRYPTION_KEY` (set once), `RBAC_REQUIRE_MFA`, optional `ADMIN_URL`, `ADMIN_ALLOWED_IPS`
- `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS` include the Vercel domain

Frontend (Vercel, build time):
- `REACT_APP_API_URL=/api`
- `REACT_APP_STREAM_API_URL=https://<render-host>/api` (agent streams go direct)
- `REACT_APP_GOOGLE_CLIENT_ID`, `REACT_APP_POLAR_PRO_PRODUCT_ID`
- `CI=false`, `DISABLE_ESLINT_PLUGIN=true` (CRA treats lint warnings as errors in CI)

## Free-tier limits to know

- **Supabase pauses inactive projects** → `EAUTHQUERY ... connection to database not available`.
  Keep the database queried regularly or upgrade. See [TROUBLESHOOTING.md](TROUBLESHOOTING.md).
- **Render free:** 512 MB RAM, sleeps after 15 min idle, no background worker.
  UptimeRobot pings `https://montlify-backend-tnsi.onrender.com/healthz/` every
  5 min to keep it awake (and emails on downtime). Staying up 24/7 uses ~744 of
  the ~750 free instance hours/month, so a second free service would run out.
  `/healthz/` skips the DB; the daily scheduled job keeps Supabase from pausing.
- **Groq free:** ~100k tokens/day per key; add more keys or a paid tier.

## Before charging customers

Move to plans without pausing or sleeping (Supabase Pro, a paid Render
instance + a Celery worker and beat), set up daily backups with a tested
restore, and add a status page. See [PRODUCTION_CHECKLIST.md](archive/PRODUCTION_CHECKLIST.md).
