# Development Guide

## Setup

### Docker (all services)

```bash
cp .env.example .env            # set GROQ_API_KEY; everything else works as-is
docker compose -f docker-compose.dev.yml up
```

For agents that search the real web, also set `TAVILY_API_KEY` (free tier at
[tavily.com](https://app.tavily.com)). Without it, web search falls back to
Wikipedia only and agents answer much less well than on the hosted site; the
backend logs a warning when that happens.

The backend runs `migrate` and `init_db.py` on every start, so the database is
ready when the backend turns healthy (about two minutes). For an admin account,
set `DJANGO_SUPERUSER_EMAIL` / `DJANGO_SUPERUSER_PASSWORD` in `.env` before the
first start, or run
`docker compose -f docker-compose.dev.yml exec backend python manage.py createsuperuser`.

Frontend http://localhost:3000 · API http://localhost:8000/api · Admin http://localhost:8000/admin

### Without Docker

```bash
# backend
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate        # also creates the role groups
python init_db.py               # seed tools
python manage.py createsuperuser
python manage.py runserver

# frontend (another terminal)
cd frontend && npm install && npm start
```

Locally `localhost:3000 → localhost:8000` is same-site, so the httpOnly
refresh cookie works without the production proxy.

### Staff access locally

`RBAC_REQUIRE_MFA` defaults to `True`: privileged actions need a 2FA login.
The Docker `.env.example` already sets it to `false`. Without Docker, either
enable 2FA for your user (Settings → Security) or set `RBAC_REQUIRE_MFA=False`
in `backend/.env`.

## Tests

```bash
# backend — everything (SQLite in memory, no external calls)
cd backend
pytest -q --no-cov                         # pytest.ini sets core.test_settings
pytest agents/tests -q --no-cov            # agents only
pytest tests/test_rbac.py tests/test_auth_security.py -q --no-cov

# frontend
cd frontend
CI=true npx react-scripts test --watchAll=false
npx tsc --noEmit -p .
```

CI (`.github/workflows/tests.yml`) runs the backend suite on Python 3.11 and 3.12.

## Conventions

- **Branches:** feature branches from `main`; Render and Vercel deploy `main`.
- **Migrations:** every model change needs `python manage.py makemigrations`.
- **Authorization:** never check `is_staff` / `is_pro` inline. Use
  `HasPerm('<permission>')` for staff actions and `has_feature()` /
  `RequiresFeature()` for plan features. Filter querysets by `request.user`.
- **Audit:** call `accounts.audit.record(...)` for any privileged action.
- **Dependencies:** pin upper bounds on fast-moving libraries (pydantic is
  pinned `<2.14` because 2.14 broke the MCP stack).
- **TypeScript:** keep types in `frontend/src/types/`; no `localStorage` tokens.

## How-to

### Add a new AI tool

1. Add the tool row in `backend/init_db.py` (slug, category, `is_premium`).
2. Add a method to `AIService` (`tools/ai_service.py`).
3. Add a `BaseToolView` subclass + route in `tools/views.py` / `tools/urls.py`.
4. Add the slug to `FREE_TOOL_SLUGS` or `PREMIUM_TOOL_SLUGS` in settings.
5. Frontend: component in `src/components/tools/`, register it in `pages/ToolPage.tsx`.
6. Optional: expose it to agents with `@register_tool` (see [AI_AND_LLM.md](AI_AND_LLM.md#adding-an-agent-tool)).

### Add a staff permission or role

1. Add the permission to `User.Meta.permissions` (`accounts/models.py`) and run
   `makemigrations accounts`.
2. Add it to the right roles in `ROLE_PERMISSIONS` (`accounts/rbac.py`).
3. Protect the view: `permission_classes = [IsAuthenticated, HasPerm('<codename>')]`.
4. Add the codename to `AppPermission` in `frontend/src/types/auth.ts`.
5. Add a row to the access-matrix test in `backend/tests/test_rbac.py`.

Roles are re-synced on every `migrate`.

### Add a plan feature

Add the key to both plans in `accounts/entitlements.py → _plans()`, then use
`has_feature(user, 'key')` / `feature_limit(user, 'key')`. The frontend reads
it from `user.features`.

### Add a YAML workflow

Create `backend/agents/workflows/<slug>.yaml` with `inputs`, `steps` (each
calling a registered agent tool, with `{{ inputs.x }}` / `{{ steps.<id>.output }}`
templating) and `output`. Built-in workflows are synced to the DB on first list.

## Useful debugging

- `AgentRun` / `AgentRunStep` in the Django admin show every model call, tool
  call, tokens, cost and error of an agent turn.
- `python manage.py clear_cache` clears rate-limit counters.
