# Montlify - AI Writing & Productivity Platform

Montlify is a comprehensive AI-powered platform offering 30+ tools for writing, education, research, SEO, and productivity — all for just $5/month. Built with Django REST Framework, React 18, and powered by Groq (Llama 3.3 70B).

**New: AI Agents.** Build your own AI agent — give it a persona and pick which tools it can use — then chat while it calls the right tools (via an in-process MCP server) to get work done, with a live visual flow of every step. Automated *agentic workflows* are coming next.

## 🚀 Features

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

### 🤖 AI Agents

Montlify's flagship feature. Instead of operating tools one by one, you build an **agent** and delegate to it.

- **Create named agents** — a persona (`system_prompt`) + a chosen toolset + temperature. Public "starter" agents are seeded; users create their own (free: 20 agents, Pro: 100).
- **Tool-calling loop** — the agent (Groq `llama-3.3-70b-versatile`) decides which tool fits your request, calls it, reasons about the result, and repeats — or answers directly if no tool is needed. `AGENTS_MAX_STEPS` caps steps per turn.
- **In-process MCP server** — the ~20 AI tools are exposed via a [FastMCP](https://gofastmcp.com) server (`agents/mcp_server.py`) and executed through the in-memory MCP client (`agents/services/mcp_bridge.py`) — a real MCP round-trip, no separate process.
- **Live visual flow** — the chat streams `stage` / `tool_call` / `tool_result` events over SSE; the UI shows exactly what the agent is doing (`AgentFlow.tsx`).
- **Per-user quotas** — combined daily chat + workflow runs (free: 50/day, Pro: 500/day) + hourly throttles.
- **Dual-mode widget** — the floating chatbot offers a simple **Montlify Assistant** (help + tool finder via `/api/chatbot/`) and the tool-calling **Montlify Agent**.

Surfaces: `/agents` (build/manage), `/chat` (full-screen chat), and the floating widget. See [docs/AGENTS.md](docs/AGENTS.md).

### Platform Features
- **Multi-provider LLM** — Groq (primary) with optional OpenAI / Anthropic / Ollama fallbacks; automatic fallback chain + cost estimation.
- **JWT Authentication** — Register, login, email verification, forgot/reset password
- **Polar Payments** — Pro subscription at $5/month with Polar integration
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
- Groq API — `llama-3.3-70b-versatile` (primary LLM)
- FastMCP — in-process MCP server for agent tools
- Polar Payment Integration
- BeautifulSoup4 & Newspaper3k (web scraping)
- NetworkX (knowledge graphs)

### Frontend
- React 18 + TypeScript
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
- Docker & Docker Compose
- Nginx (reverse proxy)
- GitHub Actions CI/CD
- Let's Encrypt SSL
- Render / Railway / Vercel deployment configs

## 📦 Quick Start

### Prerequisites
- Docker and Docker Compose (recommended) OR
- Node.js 18+, Python 3.11+, PostgreSQL/SQLite

### With Docker
```bash
git clone https://github.com/etisamhaq/Montlify-AI-Tools.git
cd ai-writing-platform

# Copy and configure environment variables
cp .env.example .env
# Edit .env with your GROQ_API_KEY, SECRET_KEY, etc.

# Start all services
docker-compose -f docker-compose.dev.yml up
```

Access:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000/api
- Admin Panel: http://localhost:8000/admin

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
| `POLAR_ACCESS_TOKEN` | Polar API token for payments |
| `SENDGRID_API_KEY` | SendGrid API key for emails |
| `SENTRY_DSN` | (Optional) Sentry error tracking DSN |

See `.env.example` for the full list.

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
- Login: 10 requests per 5 minutes
- Register: 15 requests per hour
- API endpoints: 100 requests per minute

```bash
# Clear rate limits if needed
cd backend && python manage.py clear_cache
```

## 📁 Project Structure

```
ai-writing-platform/
├── backend/
│   ├── accounts/          # User auth, profiles, referrals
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
│   │   ├── views.py       # DRF viewsets + SSE endpoints + tool catalogue
│   │   ├── tasks.py       # Celery: cleanup_stale_conversations, run_workflow_async
│   │   └── tests/         # pytest suite with FakeRouter + MCP isolation
│   ├── api/               # API configuration & tests
│   ├── core/              # Django settings, middleware, celery
│   ├── monitoring/        # Health checks
│   ├── payments/          # Polar payment integration
│   ├── research/          # Research assistant module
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
├── docs/
│   ├── AGENTS.md          # Agentic AI architecture, env vars, tools, workflows, testing
│   └── ...
├── nginx/                 # Nginx configs
├── scripts/               # Deployment & setup scripts
├── systemd/               # Systemd service files
├── docs/                  # Additional documentation
├── docker-compose.yml
├── docker-compose.dev.yml
└── render.yaml
```

## 🚀 Deployment

The hosted app runs on a free-tier stack:

- **Backend** → [Render](https://render.com) (native Python web service). Auto-deploys on push to `main`; runs `migrate` + `init_db` on start.
- **Frontend** → [Vercel](https://vercel.com) (Create React App). A root `vercel.json` builds the `frontend/` subdir and restricts builds to `main`.
- **Database** → [Supabase](https://supabase.com) Postgres (via `DATABASE_URL`, session pooler).
- **Cache/broker** → Render Key Value (Redis).

Both platforms deploy **only on pushes to `main`**. See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for details.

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

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

## 📧 Support

- Documentation: [docs/](docs/)
- Issues: [GitHub Issues](https://github.com/etisamhaq/Montlify-AI-Tools/issues)
- Email: montlify.tech@gmail.com

## ✅ Production Status

| Area | Status |
|------|--------|
| 30 AI Tools | ✅ Fully implemented |
| Research Assistant | ✅ Multi-source with knowledge graphs |
| Payment Integration | ✅ Polar subscriptions |
| User Auth | ✅ JWT, email verification, password reset |
| Async Tasks | ✅ Celery + Redis |
| Export (PDF/DOCX/MD) | ✅ All tools |
| Django Admin | ✅ Full model registration |
| Error Handling | ✅ ErrorBoundary + safe type checking |
| Gamification | ✅ Reward coins + referral program |
| Dark Mode | ✅ Full support |
