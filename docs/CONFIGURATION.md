# Configuration (environment variables)

All backend settings are read from the environment in `backend/core/settings.py`.
Templates: `.env.example` (root, Docker) and `backend/.env.example`.
Frontend build variables: see [FRONTEND.md](FRONTEND.md#environment-variables-build-time).

**Required in production:** `SECRET_KEY`, `DATABASE_URL`, `GROQ_API_KEY`,
`ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS` / `CSRF_TRUSTED_ORIGINS`, `REDIS_URL`.

## Core

| Variable | Default | Purpose |
|---|---|---|
| `SECRET_KEY` | dev-only key | Django signing key. Required when `DJANGO_ENV=production` |
| `DEBUG` | `False` | Never `True` in production |
| `DJANGO_ENV` | `development` | `production` enables production checks |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1,testserver` | Comma-separated hostnames |
| `SITE_URL`, `FRONTEND_URL` | `https://montlify.com`, `http://localhost:3000` | Links in emails, redirects |
| `DJANGO_LOG_LEVEL` | `INFO` | Log level |
| `SECURE_SSL_REDIRECT` | `False` | Redirect HTTP→HTTPS at Django level |

## Database & cache

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | — | Postgres URL (used when set; e.g. Supabase session pooler) |
| `DB_NAME` / `DB_USER` / `DB_PASSWORD` / `DB_HOST` / `DB_PORT` | local Postgres | Used when `DATABASE_URL` is empty |
| `DB_SSL_REQUIRE` | `True` | Require SSL to Postgres |
| `CONN_MAX_AGE` | `600` | Persistent DB connections (seconds) |
| `REDIS_URL` | `redis://127.0.0.1:6379/0` | Cache, rate limits, Celery broker/results |
| `CELERY_TASK_ALWAYS_EAGER` | `False` | `True` runs tasks inline (no worker) — hosted free tier |
| `CRON_SECRET` | — | Enables `POST /api/internal/cron/<frequent\|daily>/` for the GitHub Actions scheduler (`.github/workflows/cron.yml`); must match the repo secret of the same name. Empty = endpoint returns 404 |
| `TOOL_USAGE_RETENTION_DAYS` | `0` | Days of `ToolUsage` history the daily cleanup keeps; `0` keeps it forever |

## CORS / CSRF

| Variable | Default | Purpose |
|---|---|---|
| `CORS_ALLOWED_ORIGINS` | `http://localhost:3000,...` | Origins allowed to call the API with credentials |
| `CORS_ALLOW_ALL_ORIGINS` | `False` | Don't enable in production |
| `CSRF_TRUSTED_ORIGINS` | — | Extra trusted origins (e.g. the Vercel URL) |

## Auth, roles, 2FA

| Variable | Default | Purpose |
|---|---|---|
| `JWT_ACCESS_MINUTES` | `15` | Access-token lifetime (refresh: 7 days) |
| `AUTH_REFRESH_COOKIE_SECURE` | `not DEBUG` | `Secure` flag on the refresh cookie |
| `AUTH_REFRESH_COOKIE_SAMESITE` | `Lax` | SameSite of the refresh cookie |
| `AUTH_ALLOW_BODY_REFRESH` | `True` | Accept a refresh token in the body (migration of pre-cookie sessions) |
| `RBAC_REQUIRE_MFA` | `True` | Staff need a 2FA login for privileged actions and the Django admin |
| `MFA_ENCRYPTION_KEY` | → `SECRET_KEY` | Encrypts 2FA secrets. Set once; changing it breaks enrolled devices |
| `MFA_MAX_FAILURES` / `MFA_LOCKOUT_SECONDS` | `5` / `900` | 2FA brute-force lockout |
| `MFA_LOGIN_TOKEN_MAX_AGE` | `300` | Seconds to enter the code after the password step |
| `ADMIN_URL` | `admin/` | Django admin path |
| `ADMIN_ALLOWED_IPS` | — | Comma-separated IPs/CIDRs allowed to reach the admin |
| `GOOGLE_OAUTH_CLIENT_ID` / `_SECRET` | — | Google sign-in |

## AI providers

| Variable | Default | Purpose |
|---|---|---|
| `GROQ_API_KEY` | — | **Required.** Primary LLM |
| `GROQ_API_KEY_1` … `GROQ_API_KEY_10` | — | Extra keys for the load-balanced pool |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Model for tools (`AIService`) |
| `AI_TIMEOUT` / `AI_MAX_RETRIES` / `AI_CACHE_TTL` | `30` / `3` / `86400` | AIService behaviour |
| `USE_ASYNC_AI` | `True` | Allow async AI processing via Celery |
| `OPENROUTER_API_KEY` | — | Free fallback provider for agents when Groq is rate-limited or down (Groq then fails fast instead of waiting) |
| `OPENROUTER_MODEL` / `OPENROUTER_FALLBACK_MODELS` | `nvidia/nemotron-3-ultra-550b-a55b:free` / `nvidia/nemotron-3.5-super-vl:free,openrouter/free` | Free models with tool calling; OpenRouter tries the backups in order |
| `OPENAI_API_KEY` / `OPENAI_MODEL` | — / `gpt-4o-mini` | Fallback provider; also enables OpenAI moderation |
| `ANTHROPIC_API_KEY` / `ANTHROPIC_MODEL` | — / `claude-3-5-sonnet-latest` | Fallback provider |
| `OLLAMA_BASE_URL` / `OLLAMA_MODEL` | — / `llama3.1:8b` | Local fallback provider |

## Agents

| Variable | Default | Purpose |
|---|---|---|
| `AGENTS_DEFAULT_PROVIDER` | `groq` | Planner provider |
| `AGENTS_FALLBACK_PROVIDERS` | `groq,openrouter` | Comma-separated fallback chain (`groq`, `openrouter`, `openai`, `anthropic`, `ollama`); providers without a key are skipped |
| `AGENTS_PLANNER_MODEL` | `openai/gpt-oss-120b` | Planner model |
| `AGENTS_MAX_STEPS` | `6` | Model calls per user turn |
| `AGENTS_TOOL_TIMEOUT` | `60` | Default tool timeout (seconds) |
| `AGENTS_ENABLE_MODERATION` | `True` | Input moderation |
| `AGENTS_FREE_TIER_DAILY_LIMIT` / `AGENTS_PRO_TIER_DAILY_LIMIT` | `50` / `500` | Runs per day |
| `AGENTS_MAX_AGENTS_FREE` / `AGENTS_MAX_AGENTS_PRO` | `20` / `100` | Custom agents per user |
| `AGENTS_HISTORY_MAX_MESSAGES` | `20` | Messages sent to the model |
| `AGENTS_HISTORY_SUMMARY_BATCH` | `10` | Summary refresh step |
| `AGENTS_HISTORY_MAX_CHARS` | `24000` | History size cap |
| `AGENTS_HISTORY_TOOL_RESULT_CHARS` | `1500` | Old tool output cap |
| `AGENTS_TOOL_RESULT_MAX_CHARS` | `8000` | Longest tool result sent to the model in the current turn |
| `AGENTS_TOOL_RESULT_OLD_CHARS` | `2000` | Tool results from earlier steps of the same run are cut to this |
| `AGENTS_RATE_LIMIT_MAX_WAIT_S` | `8` | When every provider is rate-limited, wait at most this long (seconds) and try the chain once more |
| `AGENTS_STUCK_RUN_MINUTES` | `15` | A running run with no step saved for this long counts as interrupted |
| `AGENTS_RESUME_BATCH` | `2` | Interrupted runs the cron resumes per call |
| `AGENTS_MAX_RESUMES` | `1` | Times one run may be resumed before it is marked failed |
| `AGENTS_RESUME_MAX_AGE_HOURS` | `12` | Older interrupted runs are marked failed instead of resumed |
| `AGENTS_APPROVAL_TTL_MINUTES` | `1440` | A tool call waiting for the user's approval expires (and the run ends) after this long |

### AI spend limits

Costs are the estimates in `agents/llm.py` and `ToolUsage.cost`; they cover agent runs and the AI tools together.

| Variable | Default | Purpose |
|---|---|---|
| `AI_FREE_MONTHLY_BUDGET_USD` / `AI_PRO_MONTHLY_BUDGET_USD` | `1.00` / `10.00` | Monthly AI spend per user. Past it, agent runs and tools return HTTP 429 with code `budget_exceeded`. Staff with `bypass_plan_limits` have no limit |
| `AI_SPEND_CACHE_SECONDS` | `60` | How long a user's month-to-date spend is cached |
| `AGENTS_RUN_MAX_TOKENS` | `60000` | Tokens one run may use; near the cap the agent writes its final answer, past it the run stops |
| `AGENTS_RUN_MAX_COST_USD` | `0.05` | Estimated cost one run may reach (same behaviour) |
| `AGENTS_RUN_MAX_SECONDS` | `240` | Wall-clock time one run may take (same behaviour) |
| `AGENTS_GLOBAL_DAILY_BUDGET_USD` | `5.00` | Circuit breaker: once all users together spend this much today, new agent model calls are refused until tomorrow (UTC). `0` turns it off |

### Personal agents (memory, My Files, routines, connections)

| Variable | Default | Purpose |
|----------|---------|---------|
| `AGENTS_MEMORY_PROMPT_MAX_CHARS` | `2500` | Most memory text added to the agent's prompt (newest facts first) |
| `AGENTS_FILES_MAX_UPLOAD_MB` | `10` | Largest file a user may upload to My Files |
| `EMBEDDINGS_PROVIDER` | `auto` | `gemini`, `openai`, `jina`, `none` or `auto` (the first with a key). Without one, My Files search is keyword-only |
| `EMBEDDINGS_DIMENSIONS` | `768` | Vector size requested from the embeddings provider |
| `GEMINI_API_KEY` / `JINA_API_KEY` | empty | Keys for those embeddings providers (OpenAI uses `OPENAI_API_KEY`) |
| `AGENTS_ROUTINES_TIME_BUDGET_S` | `170` | Seconds one cron call may spend running due routines (the GitHub Actions curl allows 240) |
| `AGENTS_ROUTINES_BATCH` | `5` | Most routines run per cron call; the rest run on the next call |
| `BACKEND_URL` | `http://localhost:8000` | Public backend URL, used to build the Google redirect URI |
| `GOOGLE_AGENT_CLIENT_ID` / `GOOGLE_AGENT_CLIENT_SECRET` | empty | Google OAuth Web client created with "Use this client for an AI-powered agent". Empty hides Google connections |
| `GOOGLE_AGENT_REDIRECT_URI` | `BACKEND_URL` + `/api/agents/chat/connections/google/callback/` | Must match the redirect URI registered on the client |
| `CONNECTOR_ENCRYPTION_KEY` | derived from `SECRET_KEY` | Fernet key for stored OAuth tokens. Changing it (or `SECRET_KEY` when unset) means users reconnect |

Plan limits (Free / Pro): 50 / 500 memory facts, 10 / 200 files with
400 / 6,000 chunks, 2 / 20 routines (`accounts/entitlements.py`).

## Web search

| Variable | Default | Purpose |
|---|---|---|
| `WEB_SEARCH_PROVIDER` | `auto` | `auto`, `tavily`, `brave`, `serper`, `wikipedia` |
| `TAVILY_API_KEY` / `BRAVE_SEARCH_API_KEY` / `SERPER_API_KEY` | — | Set at least one for real web search (Tavily recommended; free tier). Without any, search uses Wikipedia only and the backend logs a warning |
| `WEB_SEARCH_TIMEOUT` | `10` | Seconds per search request |
| `WEB_SEARCH_CACHE_TTL` | `3600` | Result cache (seconds) |

## Payments

| Variable | Purpose |
|---|---|
| `POLAR_ACCESS_TOKEN` | Polar API token |
| `POLAR_WEBHOOK_SECRET` | Verifies Polar webhooks |
| `POLAR_PRO_MONTHLY_PRODUCT_ID` | Pro product |
| `POLAR_CUSTOMER_PORTAL_URL` | Billing portal link |

## Email

| Variable | Default | Purpose |
|---|---|---|
| `RESEND_API_KEY` | — | Sends email through the Resend HTTP API (preferred; works on Render free tier, which blocks SMTP). The `DEFAULT_FROM_EMAIL` domain must be verified in Resend |
| `SENDGRID_API_KEY` | — | SendGrid API, used only when `RESEND_API_KEY` is empty. With neither set, emails print to the console |
| `EMAIL_HOST` / `EMAIL_HOST_USER` | `smtp.sendgrid.net` / `apikey` | SMTP (only `settings_production.py`, when Resend is not configured) |
| `DEFAULT_FROM_EMAIL` | `noreply@montlify.com` | Sender |

## Media storage (S3-compatible)

When `AWS_STORAGE_BUCKET_NAME` is set, uploads go to S3-compatible storage
(AWS S3, Cloudflare R2, Supabase Storage, ...); otherwise local disk.
Variables: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_STORAGE_BUCKET_NAME`,
`AWS_S3_ENDPOINT_URL`, `AWS_S3_REGION_NAME`, `AWS_S3_CUSTOM_DOMAIN`,
`AWS_S3_ADDRESSING_STYLE`, `AWS_DEFAULT_ACL`, `AWS_QUERYSTRING_AUTH`.

## Community

`COMMUNITY_MODERATION_NEW_POSTS` (`False`), `COMMUNITY_MAX_ATTACHMENTS_PER_POST` (6),
`COMMUNITY_MAX_IMAGES_PER_POST` (4), `COMMUNITY_MAX_VIDEOS_PER_POST` (1),
`COMMUNITY_MAX_IMAGE_BYTES` (10 MB), `COMMUNITY_MAX_VIDEO_BYTES` (100 MB),
`COMMUNITY_THUMBNAIL_MAX` (640), `COMMUNITY_POST_LIST_CACHE_TTL` (45 s),
`MARKETPLACE_SUBMISSIONS_ENABLED` (`True`).

## Observability

| Variable | Purpose |
|---|---|
| `METRICS_TOKEN` | Optional. Bearer token for `/metrics`, used by the Grafana Alloy agent in `monitoring/` (403 in production when unset) |
| `SENTRY_DSN` | Backend Sentry project (`montlify-server`): errors, tracing, logs, cron check-ins. Empty = off |
| `SENTRY_TRACES_SAMPLE_RATE` | Trace sampling; default `1.0` when `DEBUG`, else `0.1` |
| `SENTRY_LOGS_LEVEL` | Python log level sent to Sentry Logs (default `INFO`); `logger.error` also creates issues |
| `SENTRY_ENVIRONMENT` / `SENTRY_RELEASE` | Default `production`/`development` from `DEBUG`, and Render's `RENDER_GIT_COMMIT` |
| `REACT_APP_SENTRY_DSN` (Vercel) | Frontend Sentry project (`montlify-frontend`), set in `src/instrument.ts`; release = `REACT_APP_VERCEL_GIT_COMMIT_SHA` |
