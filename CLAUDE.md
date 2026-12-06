# CLAUDE.md

Guidance for Claude Code (claude.ai/code) and other coding agents working in
this repository. The full documentation is in [`docs/`](docs/README.md); start
with `docs/CONCEPTS.md`.

## What this is

Montlify: 30+ AI writing and productivity tools, AI agents with streaming chat
and function calling, a research assistant, a community forum, rewards, and
staff admin pages. Free plan: 50 uses/month. Pro: $12/month for 2,000 uses
(Polar payments).

- **Backend:** Django + DRF in `backend/`. Groq is the main LLM.
- **Frontend:** React 19 + TypeScript (Create React App) in `frontend/`.
- **Database:** PostgreSQL (Supabase in production, SQLite in tests).

## Commands

```bash
# Local development (all services)
docker-compose -f docker-compose.dev.yml up

# Or run each part separately
cd backend && python manage.py migrate && python init_db.py && python manage.py runserver
cd frontend && npm install && npm start

# Backend tests (pytest.ini uses core.test_settings: SQLite, no external calls)
cd backend && pytest -q --no-cov
cd backend && pytest agents/tests -q --no-cov

# Frontend tests and type check
cd frontend && CI=true npx react-scripts test --watchAll=false
cd frontend && npx tsc --noEmit -p .

# Migrations after any model change
cd backend && python manage.py makemigrations
```

CI (`.github/workflows/tests.yml` and `ci-main.yml`) runs the backend suite.

## Backend layout (`backend/`)

- `accounts/`: users, JWT + httpOnly refresh-cookie sessions, 2FA, roles and
  permissions (`rbac.py`), plan features (`entitlements.py`), audit log,
  staff admin APIs (`admin_views.py`).
- `tools/`: the AI tools. `ai_service.py` holds all Groq calls (key pool,
  caching); `views.py` has `BaseToolView` and one view per tool; `ToolUsage`
  records each run.
- `agents/`: agent chat runtime: `llm.py` (provider router with fallbacks and
  cost estimates), `registry.py` + `tool_bindings.py` (agent tools),
  `mcp_server.py` (in-process FastMCP), `services/runner.py` (function-calling
  loop), `chat_views.py` (SSE endpoints under `/api/agents/chat/`), YAML
  workflows in `workflows/`.
- `research/`: research assistant and web search (`web_search.py`, Tavily or
  Brave).
- `payments/`: Polar subscriptions and webhooks (`polar_service.py`).
- `community/`, `rewards/`, `solutions/`, `monitoring/`, `api/`.
- `core/`: settings, URLs, middleware, Celery app, email backends (Resend),
  the cron endpoint (`cron.py`).
- `tests/`: cross-app pytest suite.

The control-plane models at the top of `agents/models.py` (workspaces,
connectors, triggers and so on) are legacy: no code uses them. They stay only
so existing tables match their migrations. The old code is on the
`archive/agent-control-plane` branch.

## Frontend layout (`frontend/src/`)

`pages/` (routes, lazy-loaded in `App.tsx`), `components/tools/` (one
component per tool, registered in `pages/ToolPage.tsx`), `services/` (axios API
client, agents SSE client, admin API), `store/authStore.ts` (Zustand),
`types/`. React Query for server state, Tailwind CSS, Framer Motion. Sentry is
set up in `instrument.ts`.

## Conventions

- Feature branches from `main`. Render (backend) and Vercel (frontend) deploy
  `main` automatically.
- Authorization: never check `is_staff` or `is_pro` inline. Use
  `HasPerm('<permission>')` for staff actions and `has_feature()` /
  `RequiresFeature()` for plan features. Filter querysets by `request.user`.
- Call `accounts.audit.record(...)` for every privileged action.
- No tokens in `localStorage`; sessions use the httpOnly refresh cookie.
- Pin upper bounds on fast-moving libraries (pydantic is pinned `<2.14`).
- Keep TypeScript types in `frontend/src/types/`.

Step-by-step recipes (adding a tool, a permission, a plan feature, a workflow)
are in `docs/DEVELOPMENT.md`.

## Production

Vercel (frontend) + Render free tier (backend) + Supabase (Postgres). There is
no background worker: Celery runs tasks inline (`CELERY_TASK_ALWAYS_EAGER`),
and a GitHub Actions cron (`.github/workflows/cron.yml`) calls
`/api/internal/cron/<frequent|daily>/` to run scheduled jobs. Email goes
through Resend's HTTP API. Errors and traces go to Sentry. See
`docs/HOSTING.md`. Self-hosting with Docker + Nginx is in `docs/DEPLOYMENT.md`.

## Environment

All variables with defaults are listed in `docs/CONFIGURATION.md`; templates
are in `.env.example` and `backend/.env.example`. Key ones: `SECRET_KEY`,
`DATABASE_URL`, `GROQ_API_KEY`, `POLAR_ACCESS_TOKEN`, `RESEND_API_KEY`,
`TAVILY_API_KEY`, `CRON_SECRET`, `SENTRY_DSN`. Never commit real values.
