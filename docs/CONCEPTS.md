# Key Concepts

The ideas you need to understand Montlify's code. Each section says what the
concept is, why it exists, and where it lives. Read this first; the other docs
go deeper.

- [Tools](#tools)
- [Usage quota and plans](#usage-quota-and-plans)
- [AIService and the Groq key pool](#aiservice-and-the-groq-key-pool)
- [LLM router and fallback chain](#llm-router-and-fallback-chain)
- [Agents](#agents)
- [The agent loop (runner)](#the-agent-loop-runner)
- [Tool registry and MCP](#tool-registry-and-mcp)
- [Conversation history budget](#conversation-history-budget)
- [Web search and research](#web-search-and-research)
- [Workflows](#workflows)
- [Streaming (SSE)](#streaming-sse)
- [Moderation and prompt-injection guard](#moderation-and-prompt-injection-guard)
- [Authentication and sessions](#authentication-and-sessions)
- [Roles and permissions (RBAC)](#roles-and-permissions-rbac)
- [Entitlements (plans)](#entitlements-plans)
- [Ownership (resource-level access)](#ownership-resource-level-access)
- [Two-factor authentication](#two-factor-authentication)
- [Audit log](#audit-log)
- [Payments and subscriptions](#payments-and-subscriptions)
- [Rewards and referrals](#rewards-and-referrals)
- [Community and moderation](#community-and-moderation)
- [Background tasks (Celery)](#background-tasks-celery)
- [Caching](#caching)
- [Observability](#observability)
- [Free-tier constraints](#free-tier-constraints)

---

## Tools

A **tool** is one AI feature (Paraphraser, Essay Writer, Resume Builder, ...).

- **Catalogue:** the `Tool` model (`tools/models.py`), seeded by `backend/init_db.py`
  (slug, name, category, `is_premium`, `is_implemented`). External tools
  (PrepZa, LogiForge, ...) are catalogue entries that link out.
- **Endpoint:** each tool is a view under `/api/tools/<slug>/` that extends
  **`BaseToolView`** (`tools/views.py`). The base class gives every tool the
  same pipeline:
  1. authenticate → check the monthly usage quota → check premium access,
  2. call the matching `AIService` method,
  3. record a `ToolUsage` row, increment counters, award reward coins,
  4. return `{success, data, ...}` (+ processing time, reward info).
- **Frontend:** one component per tool in `frontend/src/components/tools/`,
  routed by `pages/ToolPage.tsx`, using the shared `ToolInput`/`ToolOutput`.
- **Disabled tools:** Video Downloader, Video Chat, Image Comparison and
  Content Repurposer have `is_implemented=False` — their heavy dependencies
  don't fit the 512 MB hosting tier. The code is kept.

## Usage quota and plans

Two separate counters protect cost:

| Limit | Free | Pro | Where |
|---|---|---|---|
| Tool uses per month | 50 | 2,000 | `USAGE_LIMIT_FREE/PRO`, `User.get_usage_info()` |
| Agent runs per day (chat + workflows) | 50 | 500 | `AGENTS_*_TIER_DAILY_LIMIT` |
| Custom agents | 20 | 100 | `AGENTS_MAX_AGENTS_*` |
| Community posts per day | 3 | unlimited | `accounts/entitlements.py` |
| Premium tools / premium agent tools | no | yes | `PREMIUM_TOOL_SLUGS`, `is_premium` |

Monthly usage resets lazily: the first usage check in a new calendar month zeroes
the counter (`User.get_usage_info()`), so it works without a Celery worker.

## AIService and the Groq key pool

**`tools/ai_service.py` → `AIService`** is the original LLM layer: ~40 methods,
one per tool, each building a prompt and calling `_generate_completion()`.

- Provider: **Groq only**, model `GROQ_MODEL` (default `openai/gpt-oss-120b`).
- Calls go through **`GroqClientPool`** (`tools/api_key_manager.py`):
  round-robin over `GROQ_API_KEY` + `GROQ_API_KEY_1..10`, a circuit breaker per
  key (opens after 5 failures for 60 s), rate-limit tracking in Redis, retries.
- Optional response cache in Redis (24 h) when a cache key is passed.

> `gpt-oss-120b` is a *reasoning* model: it spends part of `max_tokens` thinking
> before answering. Very small `max_tokens` values can produce empty output.

## LLM router and fallback chain

**`agents/llm.py`** is the newer, provider-neutral layer used by agents.

- One interface (`chat`, `stream_chat`) over **Groq, OpenAI, Anthropic, Ollama**
  using the OpenAI message/tool-call format.
- `LLMRouter` tries `AGENTS_DEFAULT_PROVIDER` then `AGENTS_FALLBACK_PROVIDERS`,
  skipping providers without keys. A stream can only fall back if it failed
  *before* sending any token.
- Every response carries token counts; `estimate_cost_usd()` prices them from a
  built-in table, so every agent run has a cost.

Tool calls made *inside* agent tools still use `AIService` (Groq only).

## Agents

An **agent** (`agents.models.Agent`) is a saved persona: a system prompt, a set
of allowed tools (empty = all the user's tier allows), and a temperature.
Four public **starter agents** are seeded automatically. Users chat with an
agent in a **conversation** (`Conversation` → `Message` rows), and each user
turn creates an **`AgentRun`** with one **`AgentRunStep`** per model call or
tool call (tokens, cost, duration, errors) — a full audit trail.

## The agent loop (runner)

`agents/services/runner.py → AgentRunner.run()` handles one user turn:

1. Moderation → save the user message → create the run.
2. Build the prompt: persona + a fixed **tool-use policy** ("use as few tools
   as possible, don't chain") + the bounded history (below).
3. Loop up to `AGENTS_MAX_STEPS` (6): call the model with the tool schemas; if
   it asks for tools, run them, append results, loop; otherwise that's the answer.
4. Persist every step and stream events to the browser.

This is a real *function-calling agent*: the model decides which tools to use.
It is reactive (runs when a user sends a message) — there are no autonomous or
scheduled agents in the active product.

## Tool registry and MCP

- **Registry** (`agents/registry.py`): tools are registered with
  `@register_tool(name, description, parameters, category, is_premium, timeout_s)`
  in `agents/tool_bindings.py`. Most wrap an `AIService` method.
- **Schema relaxing:** Groq models often send numbers as strings, so integer /
  number / boolean parameter types are widened to also accept strings, then
  converted back (`runner._coerce_tool_args`) before the handler runs.
- **MCP:** the registry is mirrored into an in-process **FastMCP** server
  (`agents/mcp_server.py`). The runner executes tools through the in-memory MCP
  client (`agents/services/mcp_bridge.py`) on a background event loop — a real
  MCP round-trip with no extra process.

## Conversation history budget

Sending a whole long chat every turn would overflow the model's context and
Groq's rate limits. `agents/services/history.py` builds what the model sees:

- the last `AGENTS_HISTORY_MAX_MESSAGES` (20) messages, always starting on a
  user message,
- old tool outputs cut to `AGENTS_HISTORY_TOOL_RESULT_CHARS` (1,500),
- a total cap of `AGENTS_HISTORY_MAX_CHARS` (24,000), dropping oldest turns,
- a **rolling summary** of everything older, stored on the conversation and
  refreshed every `AGENTS_HISTORY_SUMMARY_BATCH` (10) messages.

## Web search and research

- **`research/web_search.py`**: pluggable search — **Tavily → Brave → Serper**
  (whichever has a key, or `WEB_SEARCH_PROVIDER`), falling back to **Wikipedia**.
  Results are cached for an hour.
- Agent tools: **`web_search`** (all users) and **`research_topic`** (Pro):
  search → open the top pages → write a brief with numbered `[n]` citations
  and the real source list. It never presents an answer as "researched" when
  no sources were found.
- The **Research Assistant** tool (`research/research_service.py`) is the
  heavier, saved-project pipeline: query expansion, scraping, fact extraction,
  a knowledge graph (NetworkX) and exports.

## Workflows

Two systems exist:

- **YAML workflows — active.** `agents/workflows/*.yaml` (e.g.
  `blog_from_research`) run fixed steps through `services/workflow_runner.py`
  with `{{ steps.<id>.output }}` templating. Deterministic, no planning model.
- **LangGraph `WorkflowEngine` + "enterprise control plane" — removed.**
  Approvals, connectors, triggers, marketplace, workspaces. It needed a Celery
  worker and had security issues. The code is on the `archive/agent-control-plane`
  branch; its database tables still exist (see `agents/models.py`).

## Streaming (SSE)

Agent chat and workflow runs stream **Server-Sent Events** (`text/event-stream`):
`conversation`, `run_start`, `stage`, `message_start`, `token`, `tool_call`,
`tool_result`, `message_end`, `done`, `error`. A heartbeat keeps proxies from
closing idle connections. The frontend parses them in `services/agents.ts` and
renders a live timeline (`components/agents/AgentFlow.tsx`).

## Moderation and prompt-injection guard

`agents/services/moderation.py`: regex rules block clearly harmful input (plus
OpenAI's moderation API if an OpenAI key is set). Text that looks like a
prompt-injection attempt isn't refused; the model gets an extra system message
telling it to ignore such instructions.

## Authentication and sessions

- **JWT** (djangorestframework-simplejwt). Access token: 15 min, kept **in
  memory** by the SPA. Refresh token: **httpOnly cookie** `mt_refresh` (path
  `/api/auth/`), rotated on each use; old ones are blacklisted.
- **`token_version`** on the user is embedded in every token (`tv` claim).
  Bumping it — password change/reset, deactivation, enabling/disabling 2FA,
  "sign out everywhere" — instantly invalidates every existing token.
- In production the SPA calls `/api/*` on its own domain and Vercel proxies to
  Render, so the cookie is first-party in all browsers.
- Also: email verification, password reset, Google sign-in.

Details: [AUTH_AND_RBAC.md](AUTH_AND_RBAC.md).

## Roles and permissions (RBAC)

**Roles say what staff may do.** Defined in code (`accounts/rbac.py`) as
Django Groups and synced on every `migrate`:

| Role | Can |
|---|---|
| `moderator` | moderate community content |
| `support` | manage service requests; read users' agent chats (audited) |
| `admin` | everything above + manage users and roles, audit log, billing config, API docs, Pro features |
| superuser | everything |

Views require a specific permission — `HasPerm('moderate_community')` — never
`is_staff`. `is_staff` only means "may open the Django admin". Only superusers
can grant `admin`; nobody can change their own roles.

## Entitlements (plans)

**Plans say what a customer paid for**, kept separate from roles in
`accounts/entitlements.py`: `has_feature(user, 'premium_tools')`,
`feature_limit(user, 'agents_daily_runs')`. One file maps Free/Pro to features.
The admin role's `bypass_plan_limits` permission is the only bridge.

## Ownership (resource-level access)

Users only reach their own data: querysets are filtered by `request.user`
(conversations, runs, workflow runs, service requests, saved results), so other
users' records return 404. Community authors can edit/delete their own posts and
replies; moderators can act on anyone's (audited). There is no per-object
sharing and no multi-tenant organizations yet.

## Two-factor authentication

TOTP (any authenticator app) + 10 single-use recovery codes
(`accounts/mfa.py`). Login becomes password → short-lived `mfa_token` → code.
Codes can't be replayed; 5 wrong codes lock it for 15 min. With
`RBAC_REQUIRE_MFA=true`, staff must sign in with 2FA before privileged actions
or the Django admin work.

## Audit log

`accounts.models.AuditEvent` is append-only (the model refuses updates and
deletes). `accounts/audit.py → record(action, request=..., target=...)` writes
role changes, deactivations, session revocations, 2FA changes, moderation
actions and staff views of user content. Viewable at `/admin/audit-log`.

## Payments and subscriptions

**Polar** handles checkout and billing (`payments/`). The Polar webhook
(`/api/payments/webhook/polar/`, signature-verified with `polar_sdk`) creates
and updates `Subscription` rows and sets `user.subscription_tier` /
`subscription_end_date`; `user.is_pro` is true while the end date is in the
future. Pro is shown at $12/month (`frontend/src/config/brand.ts`; the real
price is the Polar product).

## Rewards and referrals

`rewards/`: users earn **coins** for tool use (`RewardService.award_coins_for_tool_use`),
streaks and achievements, plus a signup bonus; coins can be redeemed through
`RedemptionTier`s. Each user has a **referral code**; referrals are tracked and
ranked on a leaderboard.

## Community and moderation

`community/`: categories, posts (with image/video attachments and thumbnails),
replies, likes, bookmarks, "mark as solution", reports, a leaderboard and stats.
New posts can require approval (`COMMUNITY_MODERATION_NEW_POSTS`). Moderators
approve/reject, pin, lock and remove content.

## Background tasks (Celery)

Celery + Redis run emails, research jobs and scheduled jobs (`core/celery.py`
beat: monthly usage reset, usage-limit checks, session cleanup, ...). On the
hosted free tier there is **no worker**: `CELERY_TASK_ALWAYS_EAGER=true` runs
tasks inline in the web process, so long jobs must stay short.

## Caching

Redis (Render Key Value in production; local memory in tests) caches AI
responses (24 h), web search results (1 h), the community post list (45 s,
versioned), and holds rate-limit counters and 2FA failure counters.

## Observability

- **Sentry** when `SENTRY_DSN` is set: errors, traces, logs and cron monitors.
  This is the monitoring used in production.
- **Prometheus metrics (optional)** at `/metrics` (django-prometheus),
  protected by `METRICS_TOKEN`. Nothing scrapes it in production; to get
  Grafana dashboards, run the Grafana Alloy agent from `monitoring/` on an
  always-on host (see `monitoring/README.md`).
- Request IDs and structured API logging middleware (`core/middleware.py`).
- `/healthz/` — a DB-free liveness probe.

## Free-tier constraints

The hosted stack is free-tier, which explains several design choices:
512 MB RAM (heavy tools disabled), no Celery worker (eager tasks), Supabase
pauses an inactive project (see [TROUBLESHOOTING.md](TROUBLESHOOTING.md)),
Groq free limits (~100k tokens/day per key), and cold starts (kept warm by an
UptimeRobot ping to `/healthz/` every 5 minutes). See [HOSTING.md](HOSTING.md).
