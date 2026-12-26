# Montlify — open-source agentic AI platform

**[Live demo → montlify.com](https://www.montlify.com)** · [Watch the 35-second demo video](https://www.youtube.com/watch?v=MBTz4eSRZwk) · [Documentation](docs/README.md) · [Contributing](CONTRIBUTING.md) · [Good first issues](https://github.com/etisamhaq/Montlify/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22)

![Montlify home page: AI agents that get the work done](docs/assets/screenshots/home.jpg)

### ▶️ See it in action

[![Watch the Montlify demo: an AI agent works through a goal step by step (35 seconds)](https://img.youtube.com/vi/MBTz4eSRZwk/maxresdefault.jpg)](https://www.youtube.com/watch?v=MBTz4eSRZwk)

*A 35-second tour: a real agent run, step by step, plus the ready-made agents and 30+ tools. [Watch on YouTube](https://www.youtube.com/watch?v=MBTz4eSRZwk).*

<table>
  <tr>
    <td width="50%"><img src="docs/assets/screenshots/how-it-works.png" alt="How it works: set up an agent, give it a goal, review the result"></td>
    <td width="50%"><img src="docs/assets/screenshots/starter-agents.png" alt="Ready-made agents: Research Analyst, SEO and Marketing Strategist, Writing Assistant, Study Buddy"></td>
  </tr>
  <tr>
    <td align="center">From a goal to a finished result</td>
    <td align="center">Ready-made agents for everyday goals</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/assets/screenshots/agents.png" alt="The AI Agents page: your agents and ready-made starter agents"></td>
    <td width="50%"><img src="docs/assets/screenshots/tools.png" alt="The tools page: 36 AI tools with search and filters"></td>
  </tr>
  <tr>
    <td align="center">Build your own agents</td>
    <td align="center">30+ tools the agents can use</td>
  </tr>
</table>

Montlify lets you build **AI agents that get work done**. Give an agent a role, the tools it may use, and a goal. It plans the steps, searches the live web with citations, calls the tools it needs (30+ built in, exposed through an in-process MCP server), and shows every step as it works. Every run is saved with its steps, tokens and cost.

Use the hosted version at [montlify.com](https://www.montlify.com) (free plan; Pro is $12/month), or self-host it with Docker. Built with Django REST Framework and React; Groq (`openai/gpt-oss-120b`) by default, with OpenRouter's free models as the automatic fallback and optional OpenAI, Anthropic and Ollama providers for agents.

**Where it's going:** personal agents that know you: they answer from your own files, remember your preferences, connect to Gmail and Google Calendar, and run daily routines for you. See the [roadmap](#-roadmap); every item is an open issue you can help build.

📚 **Documentation:** start with [docs/CONCEPTS.md](docs/CONCEPTS.md) — full index in [docs/README.md](docs/README.md).

## 🤖 What the agents do today

You build an **agent** and delegate a task to it, instead of operating tools one by one.

- **Create named agents** — a persona (`system_prompt`) + a chosen toolset + temperature. Public "starter" agents are seeded; users create their own (free: 20 agents, Pro: 100).
- **Tool-calling loop** — the agent (Groq `openai/gpt-oss-120b`) decides which tool fits your request, calls it, reasons about the result, and repeats — or answers directly if no tool is needed. `AGENTS_MAX_STEPS` caps steps per turn.
- **In-process MCP server** — the ~20 AI tools are exposed via a [FastMCP](https://gofastmcp.com) server (`agents/mcp_server.py`) and executed through the in-memory MCP client (`agents/services/mcp_bridge.py`) — a real MCP round-trip, no separate process.
- **Live visual flow** — the chat streams `stage` / `tool_call` / `tool_result` events over SSE; the UI shows exactly what the agent is doing (`AgentFlow.tsx`).
- **Live web search & research** — a `web_search` tool (Tavily / Brave / Serper, Wikipedia fallback) and a Pro `research_topic` tool that reads the top pages and returns a brief with numbered citations.
- **Long conversations** — the model sees the recent messages plus a rolling summary of older ones, so long chats stay within context and rate limits.
- **Per-user quotas** — combined daily chat + workflow runs (free: 50/day, Pro: 500/day) + hourly throttles.
- **Dual-mode widget** — the floating chatbot offers a simple **Montlify Assistant** (help + tool finder via `/api/chatbot/`) and the tool-calling **Montlify Agent**.

Surfaces: `/agents` (build/manage), `/chat` (full-screen chat), and the floating widget. See [docs/AGENTS.md](docs/AGENTS.md).

## 🗺️ Roadmap

Planned work, each tracked as a GitHub issue. Comments and pull requests are welcome; for the larger items, please share your design in the issue first.

**Personal agents**
- My Files: agents answer from your notes, PDFs and URLs, with citations ([#25](https://github.com/etisamhaq/Montlify/issues/25))
- Memory across conversations ([#23](https://github.com/etisamhaq/Montlify/issues/23))
- Connect Gmail, Google Calendar and Google Drive ([#26](https://github.com/etisamhaq/Montlify/issues/26))
- Daily and weekly routines delivered by email ([#27](https://github.com/etisamhaq/Montlify/issues/27))
- Ask for approval before risky actions ([#24](https://github.com/etisamhaq/Montlify/issues/24))

**New users and ready-made agents**
- Onboarding: a useful result in the first minute ([#32](https://github.com/etisamhaq/Montlify/issues/32))
- Starter agents: Job Search Coach ([#29](https://github.com/etisamhaq/Montlify/issues/29)), Travel Planner ([#30](https://github.com/etisamhaq/Montlify/issues/30)), Content Creator ([#31](https://github.com/etisamhaq/Montlify/issues/31))

**Agent quality and control**
- Clickable sources under answers ([#19](https://github.com/etisamhaq/Montlify/issues/19))
- Provider fallback for tools ([#20](https://github.com/etisamhaq/Montlify/issues/20))
- Monthly spend limits ([#21](https://github.com/etisamhaq/Montlify/issues/21))
- Quality checks with test prompts ([#22](https://github.com/etisamhaq/Montlify/issues/22))

Team features (shared workspaces, [#28](https://github.com/etisamhaq/Montlify/issues/28)) are parked for later.

New to the codebase? Start with a [good first issue](https://github.com/etisamhaq/Montlify/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22).

## 🧰 Built-in tools

The agents' toolbox. Agents pick the right tool for each step, and every tool can also be used directly.

### Writing & Content (8 tools)
| Tool | Description |
|------|-------------|
| **AI Paraphrasing Tool** | 6 modes — standard, fluency, formal, creative, simple, academic |
| **Grammar & Style Checker** | Fix errors, get style suggestions, corrected text output |
| **AI Essay Writer** | 5 essay types, 4 length options, markdown output |
| **Writing Improver** | 5 focus modes — clarity, conciseness, engagement, academic, business |
| **Title Generator** | Generate multiple title options with selectable cards |
| **Email Writer** | Professional email composition with subject + body |
| **Social Media Post Generator** | Multi-platform content with hashtag suggestions |
| **Resume Builder** | ATS score, structured preview, multi-format export |

### Education & Study (7 tools)
| Tool | Description |
|------|-------------|
| **Text Summarizer** | Paragraph/bullet modes with compression stats |
| **Citation Generator** | APA, MLA, Chicago, Harvard, IEEE styles |
| **Flashcard Creator** | Card/list views with flip interaction, CSV export |
| **Quiz Generator** | Interactive multiple-choice quizzes with scoring |
| **Course Outline Creator** | Modules, lessons, learning objectives, assessments |
| **Research Assistant** | Multi-source research with knowledge graph, export to PDF/Word/MD |
| **Content Outline Generator** | 5 types — essay, article, report, story, presentation |

### Language & Analysis (6 tools)
| Tool | Description |
|------|-------------|
| **Language Translator** | 20+ languages with searchable flag-emoji grid |
| **Tone Analyzer** | Structured tone/emotion/reading-level analysis |
| **Plagiarism Checker** | AI-powered originality scoring with suggestions |
| **Keyword Extractor** | Relevance pills, category grouping |
| **Code Generator** | Code/tests/usage tabs, complexity badges |
| **Meta Description Generator** | SEO score, SERP preview, selectable descriptions |

### SEO & Marketing (3 tools)
| Tool | Description |
|------|-------------|
| **LinkedIn Post Optimizer** | Hook/hashtag/CTA sections, 2-column layout |
| **Content Calendar** | 30-day strategy with hooks, captions, posting times |
| **Keyword Extractor** | Extract and group keywords by relevance |

### Media & Visual (1 tool)
| Tool | Description |
|------|-------------|
| **VisiSense AI** | Screen/image analysis with Q&A, translation, OCR |

> **Note:** The **Video Downloader**, **Video Chat AI**, **Image Comparison**, and **Content Repurposer** tools are temporarily **disabled** on the hosted free tier because they pull in heavy dependencies (opencv, moviepy, yt-dlp, etc.) that don't fit a 512 MB instance. The code remains in the repo — re-enable them (restore the deps in `requirements.txt` and the routes in `tools/urls.py`) on a larger instance.

### External Tools (2 tools)
| Tool | Description |
|------|-------------|
| **PrepZa** | Data Platform |
| **LogiForge** | DSA & discrete math logic builder |

### Platform Features
- **Multi-provider LLM** — Groq (primary) with optional OpenAI / Anthropic / Ollama fallbacks; automatic fallback chain + cost estimation.
- **Secure sessions** — short-lived access token in memory + httpOnly refresh cookie with rotation; instant "sign out everywhere"; email verification, password reset, Google sign-in
- **Roles & permissions (RBAC)** — moderator / support / admin roles, permission-checked APIs, users & roles admin page
- **Two-factor authentication** — authenticator apps + recovery codes; required for staff
- **Audit log** — append-only record of privileged actions
- **Usage & cost dashboard** — staff page with runs, tokens and estimated LLM cost per user, tool and agent
- **Error monitoring** — Sentry for backend and frontend errors and traces
- **Scheduled jobs** — a GitHub Actions cron calls `/api/internal/cron/` (no background worker needed)
- **Polar Payments** — Pro subscription ($12/month) with webhook-driven plan changes
- **Gamification** — Reward coins, referral program, usage tracking
- **Export** — Download results as Markdown, PDF, or DOCX
- **Dark Mode** — Full dark/light theme support
- **Responsive** — Mobile-first design with Tailwind CSS
- **Contact Form** — Backend-validated contact submissions
- **Error Boundaries** — Graceful error handling across all components
- **Django Admin** — Full admin panel for tools, usage, documents, templates, agent runs

## 🏗️ Technology Stack

### Backend
- Python 3.11 / Django 5.2
- Django REST Framework
- PostgreSQL (Supabase in prod) / SQLite (dev)
- Redis + Celery (async tasks; `CELERY_TASK_ALWAYS_EAGER` on free tier)
- Groq API — `openai/gpt-oss-120b` (primary LLM)
- FastMCP — in-process MCP server for agent tools
- Polar Payment Integration
- BeautifulSoup4 & Newspaper3k (web scraping)
- NetworkX (knowledge graphs)

### Frontend
- React 19 + TypeScript
- Tailwind CSS + Framer Motion
- React Query (TanStack Query)
- Zustand (state management)
- react-hook-form + react-hot-toast
- react-markdown + remark-gfm (rich output rendering)
- Heroicons

### Shared Components
- **ToolOutput** — Reusable output wrapper with markdown rendering, copy, export dropdown, regenerate, word/char stats
- **ToolInput** — Shared helpers: ToolTextArea, ToolOptionSelector, ToolHeader, ToolActions, ToolTips

### Infrastructure
- Hosted on Render (backend) + Vercel (frontend) + Supabase (Postgres)
- GitHub Actions: CI (backend + frontend tests) and the scheduled-jobs cron
- Resend (email), Sentry (errors and traces)
- Self-hosting: Docker & Docker Compose, Nginx reverse proxy, Let's Encrypt SSL

## 🧠 Key Concepts

A short map of how Montlify works. Each item is explained in [docs/CONCEPTS.md](docs/CONCEPTS.md).

| Concept | In one line | Code |
|---|---|---|
| **Tool** | One AI feature; every tool endpoint shares the `BaseToolView` pipeline (quota → premium check → AI call → usage + rewards) | `tools/views.py` |
| **AIService + key pool** | Prompt-per-tool layer on Groq with round-robin API keys, circuit breakers and caching | `tools/ai_service.py`, `tools/api_key_manager.py` |
| **LLM router** | Provider-neutral chat/streaming/tool-calling with a fallback chain and cost estimates | `agents/llm.py` |
| **Agent** | A saved persona + allowed tools + temperature | `agents/models.py` |
| **Agent loop** | The model decides which tools to call, sees the results and repeats (max 6 steps) | `agents/services/runner.py` |
| **MCP tools** | Agent tools registered once, served by an in-process FastMCP server | `agents/tool_bindings.py`, `agents/mcp_server.py` |
| **History budget** | Recent messages + rolling summary of older turns | `agents/services/history.py` |
| **Web search** | Tavily / Brave / Serper with Wikipedia fallback, cached | `research/web_search.py` |
| **Workflows** | Fixed YAML pipelines of agent tools | `agents/workflows/` |
| **SSE streaming** | Agent replies, tool calls and stages stream live to the browser | `agents/services/streaming.py` |
| **Sessions** | 15-min access token in memory, httpOnly rotating refresh cookie, `token_version` revocation | `accounts/tokens.py` |
| **Roles (RBAC)** | What staff may *do* — permissions grouped into roles | `accounts/rbac.py` |
| **Entitlements** | What a customer *paid for* — Free vs Pro features and limits | `accounts/entitlements.py` |
| **Ownership** | Users only ever query their own records | querysets filtered by `request.user` |
| **2FA & audit log** | TOTP for users (required for staff); append-only log of privileged actions | `accounts/mfa.py`, `accounts/audit.py` |
| **Quotas** | 50 / 2,000 tool uses per month; 50 / 500 agent runs per day | settings + entitlements |
| **Payments** | Polar checkout; webhooks set the user's plan | `payments/` |
| **Rewards** | Coins, streaks, achievements, referrals | `rewards/` |

## 📦 Quick Start

### Prerequisites
- Docker and Docker Compose (recommended) OR
- Node.js 18+, Python 3.11+, PostgreSQL/SQLite

### With Docker
```bash
git clone https://github.com/etisamhaq/Montlify.git
cd Montlify

cp .env.example .env
# Set GROQ_API_KEY in .env (free key at https://console.groq.com).
# Nothing else is required for local development.

docker compose -f docker-compose.dev.yml up
```

The first run builds the images, which takes a few minutes. After that, startup
takes about two minutes: the backend applies migrations and seeds the tools
automatically.

Access:
- Frontend: http://localhost:3000 (sign up with any email; verification is optional locally)
- Backend API: http://localhost:8000/api/
- Django admin: http://localhost:8000/admin/

To get an admin account, set `DJANGO_SUPERUSER_EMAIL` and
`DJANGO_SUPERUSER_PASSWORD` in `.env` before the first start (or run
`docker compose -f docker-compose.dev.yml exec backend python manage.py createsuperuser`).

### Manual Setup (Without Docker)

#### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python init_db.py          # Seeds all 30 tools into the database
python manage.py runserver
```

#### Frontend
```bash
cd frontend
npm install
npm start
```

## Environment Variables

| Variable | Description |
|----------|-------------|
| `SECRET_KEY` | Django secret key |
| `DATABASE_URL` | PostgreSQL connection string |
| `REDIS_URL` | Redis connection string |
| `GROQ_API_KEY` | Groq API key for AI features (primary LLM) |
| `OPENAI_API_KEY` | (Optional) OpenAI key — fallback LLM provider |
| `ANTHROPIC_API_KEY` | (Optional) Anthropic key — fallback LLM provider |
| `OLLAMA_BASE_URL` | (Optional) Local Ollama URL — fallback LLM provider |
| `AGENTS_DEFAULT_PROVIDER` | `groq` (default), `openai`, `anthropic`, `ollama` |
| `AGENTS_FALLBACK_PROVIDERS` | Comma-separated list of fallback providers |
| `AGENTS_MAX_STEPS` | Step budget per agent run (default `6`) |
| `AGENTS_TOOL_TIMEOUT` | Per-tool timeout, seconds (default `45`) |
| `AGENTS_ENABLE_MODERATION` | `true` to enable input moderation |
| `TAVILY_API_KEY` | (Recommended) Real web search for agents (or `BRAVE_SEARCH_API_KEY` / `SERPER_API_KEY`). Without one, agents search Wikipedia only |
| `RBAC_REQUIRE_MFA` | `true` (default): staff need a 2FA login for admin actions |
| `MFA_ENCRYPTION_KEY` | Key for encrypting 2FA secrets — set once and keep it |
| `ADMIN_URL` / `ADMIN_ALLOWED_IPS` | Django admin path and optional IP allow-list |
| `POLAR_ACCESS_TOKEN` | Polar API token for payments |
| `RESEND_API_KEY` | Resend API key for emails (SendGrid still supported via `SENDGRID_API_KEY`) |
| `SENTRY_DSN` | (Optional) Sentry DSN for the backend; the frontend uses `REACT_APP_SENTRY_DSN` |

See [docs/CONFIGURATION.md](docs/CONFIGURATION.md) for every variable and `.env.example` for a template.

## Testing

```bash
# Backend tests (uses pytest + DRF; covers auth, tools, agents, runner, workflow)
cd backend
DJANGO_SETTINGS_MODULE=core.test_settings pytest -q

# Backend agent tests only (33 tests covering registry, runner, moderation,
# workflows, LLM router, REST API)
DJANGO_SETTINGS_MODULE=core.test_settings pytest agents/tests -q

# Frontend tests (jest + RTL)
cd frontend
CI=true npx react-scripts test --watchAll=false

# Frontend agent tests only (SSE parser, useAgentChat hook)
CI=true npx react-scripts test --watchAll=false --testPathPattern="agents.test|useAgentChat"

# Frontend build
cd frontend && npx react-scripts build
```

### Rate Limits
- Login: 30 requests/minute per IP · Register: 15/minute · 2FA codes: 10/minute (+ lockout after 5 wrong codes)
- Public (signed-out) tool trials: 5/day
- Authenticated API: 2,000 requests/hour per user (plus Redis-backed middleware limits)

```bash
# Clear rate limits if needed
cd backend && python manage.py clear_cache
```

## 📁 Project Structure

```
Montlify/
├── backend/
│   ├── accounts/          # Users, sessions (JWT + cookie), 2FA, roles (RBAC),
│   │                      #   entitlements (plans), audit log, admin APIs
│   ├── agents/            # AI Agents: named agents, function-calling loop, MCP tools
│   │   ├── apps.py        # AppConfig (lazy-loads tool_bindings on ready)
│   │   ├── models.py      # Agent, Conversation, Message, AgentRun, AgentRunStep,
│   │   │                  #   Workflow, WorkflowRun, OutputRating
│   │   ├── registry.py    # Thread-safe ToolRegistry + AgentTool dataclass
│   │   ├── tool_bindings.py # Registers AIService tools as agent tools (@register_tool)
│   │   ├── mcp_server.py  # In-process FastMCP server built from the tool registry
│   │   ├── llm.py         # Groq / OpenAI / Anthropic / Ollama provider abstraction
│   │   │                  #   with router, fallback chain, cost estimation
│   │   ├── chat_views.py  # Agent CRUD, SSE chat, quotas, starter-agent seeding
│   │   ├── services/
│   │   │   ├── runner.py        # AgentRunner: function-calling loop + stage/SSE events
│   │   │   ├── mcp_bridge.py    # Sync↔async bridge to the FastMCP client
│   │   │   ├── workflow_runner.py # YAML workflow executor (coming soon in UI)
│   │   │   ├── streaming.py     # SSE framing + heartbeat + safe error wrapping
│   │   │   └── moderation.py    # Heuristic + prompt-injection guards
│   │   ├── workflows/     # YAML pipelines (blog_from_research, social_amplification, ...)
│   │   ├── tasks.py       # Celery: cleanup_stale_conversations
│   │   └── tests/         # pytest suite with FakeRouter + MCP isolation
│   ├── api/               # API configuration & tests
│   ├── core/              # Django settings, middleware, celery
│   ├── monitoring/        # Health checks
│   ├── payments/          # Polar payment integration
│   ├── research/          # Research assistant + web search layer (web_search.py)
│   ├── community/         # Forum, media attachments, moderation
│   ├── rewards/           # Coins, achievements, referrals
│   ├── solutions/         # Done-for-you service requests
│   ├── tools/             # All 30 AI tool views, models, serializers, admin
│   │   ├── admin.py       # Full admin registration for all models
│   │   ├── ai_service.py  # Groq AI integration with client pooling & caching
│   │   ├── models.py      # Tool, ToolUsage, Document, Template, SavedResult
│   │   ├── views.py       # BaseToolView + all tool endpoints
│   │   └── urls.py        # Tool routing (30+ endpoints)
│   ├── init_db.py         # Database seeder for all tools
│   └── manage.py
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── tools/     # Tool components + ToolOutput + ToolInput
│   │   │   ├── agents/    # AgentFlow.tsx — live visual timeline of agent stages
│   │   │   ├── ChatBot.tsx # Dual-mode floating widget (Assistant + Agent), SSE
│   │   │   ├── AssistantPane.tsx # Simple chatbot mode (/api/chatbot/)
│   │   │   └── ...
│   │   ├── hooks/
│   │   │   └── useAgentChat.ts # Reducer hook driving the streaming UX
│   │   ├── pages/
│   │   │   ├── AgentPage.tsx   # Full-screen agent workspace
│   │   │   └── ...
│   │   ├── services/
│   │   │   ├── agents.ts       # Typed client + SSE parser
│   │   │   └── api.ts          # API client (axios + JWT auto-refresh)
│   │   ├── store/         # Zustand auth store
│   │   └── App.tsx        # Lazy-loaded routes + Suspense
│   └── package.json
├── docs/                  # Full documentation — start at docs/README.md
├── nginx/                 # Nginx configs (self-hosting only)
├── scripts/               # Self-hosting deploy/backup/monitoring + load-testing/
├── docker-compose.yml     # Self-hosting stack
├── docker-compose.dev.yml # Local development stack
└── vercel.json            # Vercel build config for frontend/
```

## 🚀 Deployment

The hosted app runs on a free-tier stack:

- **Backend** → [Render](https://render.com) (native Python web service). Auto-deploys on push to `main`; runs `migrate` + `init_db` on start.
- **Frontend** → [Vercel](https://vercel.com) (Create React App). A root `vercel.json` builds the `frontend/` subdir and restricts builds to `main`.
- **Database** → [Supabase](https://supabase.com) Postgres (via `DATABASE_URL`, session pooler).
- **Cache/broker** → Render Key Value (Redis).
- **API proxy** → `vercel.json` rewrites `/api/*` to Render, so the login cookie is first-party in every browser.
- **Scheduled jobs** → a GitHub Actions cron (`.github/workflows/cron.yml`) calls `/api/internal/cron/<frequent|daily>/` with `CRON_SECRET`; Celery tasks run inline.
- **Email** → Resend HTTP API.
- **Monitoring** → Sentry for errors and traces; an UptimeRobot ping on `/healthz/` keeps the free Render instance awake.

Both platforms deploy **only on pushes to `main`**. See [docs/HOSTING.md](docs/HOSTING.md) for the hosted setup and [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for self-hosting.

Self-host with Docker:

```bash
docker-compose up -d
docker-compose exec backend python manage.py migrate
docker-compose exec backend python manage.py createsuperuser
docker-compose exec backend python init_db.py
```

## 🤝 Contributing

Contributions are welcome! Please read **[CONTRIBUTING.md](CONTRIBUTING.md)** for the full workflow, coding standards, and how to add a new tool or agent tool. By participating you agree to our **[Code of Conduct](CODE_OF_CONDUCT.md)**.

Quick version:
1. Fork & branch from `main` (`git checkout -b feature/your-feature`)
2. Make your change + add/adjust tests
3. Run the test suites (backend `pytest`, frontend `react-scripts test` + `build`)
4. Open a Pull Request against `main` with a clear description

To report a security issue, see **[SECURITY.md](SECURITY.md)** — please do **not** open a public issue.

## 📚 Documentation

| Topic | Doc |
|---|---|
| Key concepts | [docs/CONCEPTS.md](docs/CONCEPTS.md) |
| Architecture & request flows | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| Backend / Frontend guides | [docs/BACKEND.md](docs/BACKEND.md) · [docs/FRONTEND.md](docs/FRONTEND.md) |
| API reference | [docs/API_REFERENCE.md](docs/API_REFERENCE.md) |
| AI, agents & web search | [docs/AI_AND_LLM.md](docs/AI_AND_LLM.md) · [docs/AGENTS.md](docs/AGENTS.md) |
| Auth, roles, 2FA | [docs/AUTH_AND_RBAC.md](docs/AUTH_AND_RBAC.md) |
| Configuration | [docs/CONFIGURATION.md](docs/CONFIGURATION.md) |
| Development & testing | [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) |
| Hosting & troubleshooting | [docs/HOSTING.md](docs/HOSTING.md) · [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) |

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

## 📧 Support

- Documentation: [docs/](docs/)
- Issues: [GitHub Issues](https://github.com/etisamhaq/Montlify/issues)
- Email: montlify.tech@gmail.com

## ✅ Production Status

| Area | Status |
|------|--------|
| 30+ AI Tools | ✅ Fully implemented (36 seeded) |
| Research Assistant | ✅ Multi-source with knowledge graphs |
| Payment Integration | ✅ Polar subscriptions |
| User Auth | ✅ JWT + httpOnly refresh cookie, email verification, password reset, Google |
| Roles & Permissions | ✅ Moderator / support / admin roles, audited admin APIs |
| Two-factor Auth | ✅ TOTP + recovery codes, required for staff |
| AI Agents | ✅ Tool-calling agents, MCP tools, web search with citations |
| Personal agents (files, memory, connectors, routines) | 🗺️ On the [roadmap](#-roadmap) |
| Teams / Organizations | ⏸️ Later (single-user accounts for now) |
| Async Tasks | ✅ Celery + Redis (inline/eager on the hosted free tier) |
| Scheduled Jobs | ✅ GitHub Actions cron → `/api/internal/cron/` |
| Usage & Cost Dashboard | ✅ Staff page: runs, tokens, estimated cost |
| Error Monitoring | ✅ Sentry (backend + frontend) |
| Export (PDF/DOCX/MD) | ✅ All tools |
| Django Admin | ✅ Full model registration |
| Error Handling | ✅ ErrorBoundary + safe type checking |
| Gamification | ✅ Reward coins + referral program |
| Dark Mode | ✅ Full support |
