# Backend (Django)

`backend/` — Django 5.2 + Django REST Framework, Python 3.11.

## Layout

```
backend/
├── core/            settings.py, settings_production.py, test_settings.py,
│                    urls.py, middleware.py, celery.py, health.py, metrics.py, sitemap.py
├── accounts/        users, sessions, 2FA, RBAC, entitlements, audit log
├── tools/           tool catalogue + endpoints, AIService, key pool, exports, marketplace
├── agents/          agents, chat runtime, LLM router, MCP tools, workflows
├── research/        research projects, web search, scraping, knowledge graphs
├── payments/        Polar subscriptions, invoices, usage quota, webhooks
├── rewards/         coins, streaks, achievements, redemptions, referrals
├── community/       forum, media attachments, moderation
├── solutions/       service requests, call bookings
├── api/             dashboard stats, contact, chatbot, Swagger
├── templates/       email templates, admin login (2FA)
├── tests/           cross-app test suite (pytest)
└── init_db.py       seeds tools, templates, marketplace, community categories
```

## Models by app

| App | Models |
|---|---|
| `accounts` | `User` (email login, plan fields, usage counters, referral code, `token_version`), `PasswordResetToken`, `EmailVerificationToken`, `AuditEvent`, `MFADevice` |
| `tools` | `Tool`, `ToolUsage`, `Document`, `Template`, `SavedResult`, `SavedRoadmap`, `SavedDecisionMatrix`, `SavedItinerary`, `SharedResult`, `MarketplaceTool`, `MarketplaceSubmission`, `MarketplaceToolClick` |
| `agents` (active) | `Agent`, `Conversation` (+ rolling `history_summary`), `Message`, `AgentRun`, `AgentRunStep`, `Workflow`, `WorkflowRun`, `OutputRating` |
| `agents` (legacy tables) | `AgentWorkspace*`, `AgentWorkflowTemplate*`, `AgentWorkflowRun`, approvals, connectors, memory, orchestration, marketplace, SSO, alerts. Models of the removed enterprise control plane, kept only so the existing tables match their migrations; no code uses them. The old code is on the `archive/agent-control-plane` branch. |
| `payments` | `Subscription`, `Payment`, `UsageQuota`, `Invoice` |
| `research` | `ResearchProject`, `ResearchSource`, `ResearchFact`, `KnowledgeNode`, `KnowledgeEdge`, `ResearchExport` |
| `rewards` | `CoinBalance`, `CoinTransaction`, `UserStreak`, `UserAchievement`, `RedemptionTier`, `Referral` |
| `community` | `Category`, `Post`, `Reply`, `PostLike`, `ReplyLike`, `Bookmark`, `PostAttachment`, `ContentReport` |
| `solutions` | `ServiceRequest`, `BookCallRequest` |

Most models set an explicit `db_table` (e.g. `users`, `tools`, `tool_usages`),
so database table names differ from Django's `app_model` default.

## Key modules

| Module | Purpose |
|---|---|
| `tools/views.py → BaseToolView` | Shared pipeline for every tool endpoint (quota, premium, usage, rewards, response format) |
| `tools/ai_service.py → AIService` | Prompt + Groq call per tool |
| `tools/api_key_manager.py` | Groq key pool with circuit breakers |
| `tools/permissions.py` | `HasUsageQuota`, `IsPremiumUser` (entitlement-based) |
| `agents/llm.py` | Multi-provider router, streaming, cost estimates |
| `agents/services/runner.py` | Agent function-calling loop |
| `agents/services/history.py` | Bounded history + rolling summary |
| `agents/tool_bindings.py`, `registry.py`, `mcp_server.py`, `services/mcp_bridge.py` | Agent tools and their MCP execution |
| `agents/services/workflow_runner.py` | YAML workflows |
| `agents/chat_views.py`, `chat_urls.py` | Agent/conversation/run/workflow APIs + SSE |
| `research/web_search.py` | Tavily / Brave / Serper / Wikipedia search |
| `research/research_service.py`, `scraping_service.py` | Research projects and page extraction |
| `accounts/rbac.py`, `permissions.py`, `entitlements.py` | Roles, permission classes, plans |
| `accounts/tokens.py`, `authentication.py`, `mfa.py`, `audit.py` | Sessions, revocation, 2FA, audit log |
| `accounts/usage_analytics.py` | Admin usage & cost report (tools + agent runs) |
| `tools/usage_meter.py` | Records real Groq tokens/cost per tool request onto `ToolUsage` (`metered`, `model`, `prompt_tokens`, `completion_tokens`, `cost_usd`) |
| `payments/polar_service.py`, `payments/views.py` | Polar API + webhook handling |
| `rewards/services.py → RewardService` | Coins, signup bonus, referrals |

## Response conventions

- Tool endpoints: `{"success": true, "data": ..., "processing_time": ..., "rewards": ...}`;
  errors use HTTP status + `{"error": ...}` or DRF's `{"detail": ...}`.
- Privileged endpoints that need 2FA return `403 {"detail": ..., "code": "mfa_required"}`.
- List endpoints use page-number pagination (`PAGE_SIZE = 20`).

## Middleware (order matters)

`PrometheusBefore` → `SecurityMiddleware` → `AdminIPAllowlistMiddleware` →
WhiteNoise → CORS → sessions → common → CSRF → auth → messages → clickjacking →
`SecurityHeadersMiddleware` → `RequestIDMiddleware` → `RateLimitMiddleware` →
`UsageTrackingMiddleware` → `APILoggingMiddleware` → tools optimization/health →
`PrometheusAfter`.

## Celery

`core/celery.py`. Beat schedule includes `reset_monthly_usage` (daily),
`check_usage_limits` (hourly), `cleanup_old_sessions` (daily) and agent
maintenance tasks. With `CELERY_TASK_ALWAYS_EAGER=true` (hosted free tier)
tasks run inline and **beat does not run**. Instead, GitHub Actions
(`.github/workflows/cron.yml`) calls the secret-protected endpoint in
`core/cron.py`:

| Group | When | Jobs |
|---|---|---|
| `frequent` | every 6 h | `check_usage_limits`, `monitor_api_keys` |
| `daily` | 02:30 UTC | `cleanup_old_sessions` (expired sessions, JWT refresh tokens, old reset/verification tokens), `reset_monthly_usage`, `cleanup_stale_conversations` (archives chats idle 30+ days) |

Run one by hand from the Actions tab (**Scheduled jobs → Run workflow**).
The Celery app is loaded in `core/__init__.py`; without that, `@shared_task`
ignores the `CELERY_*` settings. (Monthly tool usage is also reset lazily in
`User.get_usage_info()`.)

## Management commands & scripts

| Command | Purpose |
|---|---|
| `python manage.py migrate` | Also syncs role groups (post_migrate) |
| `python init_db.py` | Seed/refresh tools, templates, marketplace, community categories |
| `python manage.py createsuperuser` | Create a superuser (all permissions) |
| `python manage.py seed_community` | Sample community content |
| `python manage.py clear_cache` | Clear cache (e.g. rate-limit counters) |
| `python manage.py populate_tools` / `populate_tool_seo` | Refresh tool rows / SEO metadata |
| `python manage.py process_usage_analytics` | Aggregate usage analytics |

## Settings files

- `core/settings.py` — base settings, env-driven.
- `core/settings_production.py` — production overrides (imports base).
- `core/test_settings.py` — SQLite in memory, local-memory cache, eager Celery,
  throttles relaxed, `RBAC_REQUIRE_MFA=False` (dedicated tests turn it on).

All variables: [CONFIGURATION.md](CONFIGURATION.md).
