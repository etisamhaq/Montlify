# Architecture

## System overview

```mermaid
flowchart LR
    U[Browser<br/>React SPA] -->|HTTPS /api/*| V[Vercel<br/>static site + /api proxy]
    U -.->|SSE agent streams<br/>Bearer token| R
    V -->|rewrite /api/*| R[Render<br/>Django + DRF + Gunicorn]
    R --> DB[(Supabase<br/>PostgreSQL)]
    R --> KV[(Render Key Value<br/>Redis)]
    R --> S3[(Supabase Storage<br/>S3 media)]
    R --> G[Groq LLM API]
    R -.->|optional fallback| O[OpenAI / Anthropic / Ollama]
    R --> W[Tavily / Brave / Serper<br/>Wikipedia]
    R --> P[Polar payments]
    P -->|webhooks| R
    R --> E[Resend email]
    R --> SN[Sentry]
    A[Grafana Alloy<br/>optional] -.->|scrape /metrics| R
    A -.-> GC[Grafana Cloud]
```

| Layer | Technology | Notes |
|---|---|---|
| Frontend | React 19 + TypeScript (CRA), Tailwind, React Query, Zustand | Hosted on Vercel; `/api/*` proxied to Render |
| API | Django 5.2 + Django REST Framework | One Gunicorn worker, 4 threads (free tier) |
| Database | PostgreSQL (Supabase, session pooler) | SQLite in tests |
| Cache / broker | Redis | Rate limits, AI cache, search cache, Celery broker |
| Async jobs | Celery | Eager (inline) on the free tier — no worker |
| AI | Groq (`openai/gpt-oss-120b`) | Optional OpenAI / Anthropic / Ollama fallbacks for agents |
| Agent tools | FastMCP in-process server | Real MCP round-trip, no extra process |
| Payments | Polar | Webhook-driven subscription state |
| Media | S3-compatible storage (Supabase Storage) | Falls back to local disk |
| Monitoring | Sentry, UptimeRobot; optional Prometheus → Grafana | `/metrics` is token-protected; no Alloy agent runs in production |

## Backend apps

| App | Responsibility |
|---|---|
| `core` | Settings, URLs, middleware, Celery, health, metrics, sitemaps |
| `accounts` | Users, JWT sessions, 2FA, roles (RBAC), entitlements, audit log |
| `tools` | Tool catalogue, `BaseToolView` + every tool endpoint, `AIService`, key pool, exports, sharing, marketplace |
| `agents` | Agents, conversations, LLM router, runner, MCP tools, workflows, SSE |
| `research` | Research projects, web search layer, scraping, knowledge graphs |
| `payments` | Polar checkout, subscriptions, invoices, usage quota, webhooks |
| `rewards` | Coins, streaks, achievements, redemptions, referrals |
| `community` | Forum: posts, replies, media, likes, reports, moderation |
| `solutions` | Done-for-you service requests and call bookings |
| `api` | Dashboard stats, contact form, chatbot, Swagger docs |

More: [BACKEND.md](BACKEND.md). Frontend: [FRONTEND.md](FRONTEND.md).

## Request lifecycles

### 1. Using a tool

```mermaid
sequenceDiagram
    participant UI as Tool component
    participant API as BaseToolView (/api/tools/<slug>/)
    participant AI as AIService
    participant Pool as GroqClientPool
    participant G as Groq
    UI->>API: POST input (Bearer access token)
    API->>API: auth → monthly quota → premium (entitlements)
    API->>AI: e.g. paraphrase(text, mode)
    AI->>Pool: execute_with_retry
    Pool->>G: chat.completions (rotating keys)
    G-->>AI: completion
    API->>API: ToolUsage + counters + reward coins
    API-->>UI: {success, data, processing_time, rewards}
```

### 2. An agent chat turn

```mermaid
sequenceDiagram
    participant UI as Chat (useAgentChat)
    participant V as stream_chat (SSE)
    participant R as AgentRunner
    participant L as LLMRouter
    participant M as FastMCP tools
    UI->>V: POST message (+agent, conversation)
    V->>V: daily quota, resolve agent persona/tools
    V->>R: run()
    R->>R: moderation, save message, bounded history (+summary)
    loop up to AGENTS_MAX_STEPS
        R->>L: stream_chat(messages, tool schemas)
        L-->>UI: token events
        alt model requests tools
            R->>M: call_tool(name, args)
            M-->>R: result
            R-->>UI: tool_call / tool_result events
        else final answer
            R-->>UI: done (tokens, cost)
        end
    end
```

### 3. Sign-in and session refresh

```mermaid
sequenceDiagram
    participant UI as SPA
    participant A as /api/auth
    UI->>A: POST login/ (email, password)
    alt 2FA enabled
        A-->>UI: {mfa_required, mfa_token}
        UI->>A: POST mfa/verify/ (mfa_token, code)
    end
    A-->>UI: {user, tokens.access} + Set-Cookie mt_refresh (httpOnly)
    Note over UI: access token kept in memory (15 min)
    UI->>A: POST token/refresh/ (cookie + X-Requested-With)
    A-->>UI: {access} + rotated cookie
```

### 4. Subscription change

Polar checkout → Polar sends `subscription.*` webhooks → signature verified →
`Subscription` updated and `user.subscription_tier` / `subscription_end_date`
set → `user.is_pro` → entitlements change on the next request.

## Security model (summary)

- Every endpoint requires a signed-in user unless explicitly public.
- Authorization layers: **authentication** (JWT + `token_version`) →
  **ownership** (querysets filtered to the user) → **plan** (entitlements) →
  **role permission** (`HasPerm`, + 2FA for staff).
- Privileged actions are recorded in the append-only audit log.
- Rate limits: DRF throttles (login, register, 2FA, uploads, agent chat) and
  Redis-backed middleware.

See [AUTH_AND_RBAC.md](AUTH_AND_RBAC.md) and [CONCEPTS.md](CONCEPTS.md).
