# Troubleshooting

## Database: `FATAL: (EAUTHQUERY) authentication query failed: connection to database not available`

The Supabase pooler couldn't reach Postgres, almost always because the free
project **was paused for inactivity** (or is still restoring). Credentials are
fine. Check the project status in Supabase (`ACTIVE_HEALTHY`), restore it if
paused, wait a minute, retry. Prevent it with regular DB activity or a paid plan.

## Agent tool calls fail / CI: `ImportError: cannot import name 'eval_type_backport'`

pydantic 2.14 removed an internal function the MCP stack imports. `requirements.txt`
pins `pydantic<2.14`. If it reappears, check that the pin survived a dependency update.

## `404 model_not_found` from Groq

The model was decommissioned or renamed. Update **both** the code default and
the Render env vars `GROQ_MODEL` and `AGENTS_PLANNER_MODEL` — env values win.

## Empty AI output

`gpt-oss-120b` is a reasoning model; with a small `max_tokens` it may use the
whole budget thinking. Increase `max_tokens` for that call.

## "The AI is temporarily rate-limited"

Groq daily/minute limits were hit. Add `GROQ_API_KEY_1..N`, configure fallback
providers for agents, or move to a paid Groq tier.

## `429 Too many requests` on login / API

Throttles: login 30/min, register 15/min, 2FA 10/min per IP; Redis-backed
middleware limits too. Locally: `python manage.py clear_cache`.

## `403 {"code": "mfa_required"}`

The account has a staff role and `RBAC_REQUIRE_MFA` is on. Enable 2FA in
Settings → Security, then sign in again (the session must come from a 2FA login).

## Locked out of 2FA

Use a recovery code at the login prompt. Without one, a superuser deletes the
user's **MFA device** in the Django admin; the user can then sign in with the
password and enroll again. If *every* user's codes stopped working,
`MFA_ENCRYPTION_KEY` (or `SECRET_KEY`, if that key is unset) changed.

## Signed out unexpectedly / refresh fails

- Password change/reset, 2FA changes, deactivation or "sign out everywhere"
  revoke all sessions — expected.
- In production the SPA must call the API through `/api` (Vercel proxy). If
  `REACT_APP_API_URL` points straight at Render, Safari blocks the cookie and
  sessions end after 15 minutes.
- The refresh call needs the `X-Requested-With: XMLHttpRequest` header.

## Web search only returns Wikipedia

No search key is configured. Set `TAVILY_API_KEY` (or Brave/Serper) on Render.

## Long agent replies cut off / slow first request

The free Render instance may be cold-starting (first request after idle). The
frontend retries GETs and shows "waking up the server". Agent streams can be
sent directly to Render with `REACT_APP_STREAM_API_URL` to avoid proxy limits.

## Scheduled jobs don't run

With `CELERY_TASK_ALWAYS_EAGER=true` and no worker there is no Celery beat, so
periodic tasks (usage-limit checks, session cleanup, ...) don't run. Monthly tool
usage still resets, because it's reset lazily on the first check of a new month.
