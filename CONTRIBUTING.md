# Contributing to Montlify

Thanks for your interest in improving Montlify! This guide covers how to set up the project, our standards, and the workflow for getting a change merged. By participating you agree to the [Code of Conduct](CODE_OF_CONDUCT.md).

> **Status:** Montlify is developed in a private repo today and will be open-sourced later. These guidelines apply now for internal contributors and will carry over to the public repo.

## Table of contents
- [Ways to contribute](#ways-to-contribute)
- [Development setup](#development-setup)
- [Branching & workflow](#branching--workflow)
- [Coding standards](#coding-standards)
- [Testing](#testing)
- [Commit messages](#commit-messages)
- [Pull request checklist](#pull-request-checklist)
- [Adding a new AI tool](#adding-a-new-ai-tool)
- [Adding a new agent tool (MCP)](#adding-a-new-agent-tool-mcp)
- [Reporting bugs & requesting features](#reporting-bugs--requesting-features)
- [Security](#security)

## Ways to contribute
- 🐛 **Bug fixes** — reproduce, fix, add a regression test.
- ✨ **Features** — open an issue first to align on scope for anything non-trivial.
- 🧰 **New tools / agent tools** — see the guides below.
- 📝 **Docs** — README, `docs/`, code comments, examples.
- ♿ **Accessibility, i18n, performance** — always welcome.

## Development setup

The quickest way is Docker (see the [README Quick Start](README.md#-quick-start)):

```bash
cp .env.example .env             # set GROQ_API_KEY
docker compose -f docker-compose.dev.yml up
```

Without Docker:

```bash
# Backend
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env             # backend/.env.example; set GROQ_API_KEY
python manage.py migrate
python init_db.py                # seed tools
python manage.py runserver

# Frontend
cd frontend
npm install
npm start
```

You need a **Groq API key** (`GROQ_API_KEY`) and `GROQ_MODEL=openai/gpt-oss-120b` for AI features to work. Redis is required for caching / the Groq client pool.

If you work on agents, also set a **Tavily key** (`TAVILY_API_KEY`, free tier at [tavily.com](https://app.tavily.com)). Without it, agent web search falls back to Wikipedia only, so agents can't look up products, news or prices and their answers are much weaker than on the hosted site.

## Branching & workflow

- The default and deploy branch is **`main`** — pushes to `main` auto-deploy to Render (backend) and Vercel (frontend). **Never push directly to `main`.**
- Branch from `main`: `feature/<short-name>`, `fix/<short-name>`, or `docs/<short-name>`.
- Keep PRs focused and reasonably small. Rebase on `main` before requesting review.
- Open a Pull Request **against `main`** with a clear description of what and why.

## Coding standards

**Backend (Python / Django)**
- Follow **PEP 8**; format with **Black** and lint with **flake8** (both are in `requirements.txt`).
- Type hints where they add clarity. Prefer lazy imports for heavy/optional deps.
- New models require a migration (`python manage.py makemigrations`). Migrations must be committed.
- Don't leak secrets or raw provider errors to users; surface friendly messages.

**Frontend (React / TypeScript)**
- **ESLint + Prettier**, TypeScript strict. No `any` unless justified.
- Reuse the shared components (`ToolOutput`, `ToolInput`, hooks) instead of duplicating.
- Server state via **React Query**; client/auth state via **Zustand**. Match the surrounding code's style.
- Keep bundles lean — the production build must succeed with `CI=false` (matches Vercel).

## Testing

Add or update tests for any behavior change. A PR that changes product code with no test coverage should explain why.

```bash
# Backend (pytest + DRF)
cd backend
DJANGO_SETTINGS_MODULE=core.test_settings pytest -q
DJANGO_SETTINGS_MODULE=core.test_settings pytest agents/tests -q   # agents only

# Frontend
cd frontend
CI=true npx react-scripts test --watchAll=false
CI=false npx react-scripts build     # must compile
```

CI runs the backend suite (Python 3.11 & 3.12) and a frontend build/test job on every PR — keep it green.

## Commit messages

- Use imperative mood: "Add X", "Fix Y", not "Added"/"Fixes".
- First line ≤ ~72 chars; add a body explaining *why* for non-trivial changes.
- Reference issues where relevant (`Fixes #123`).

## Pull request checklist

- [ ] Branched from `main`; PR targets `main`
- [ ] Tests added/updated and passing locally
- [ ] Backend: migrations committed if models changed
- [ ] Frontend: `react-scripts build` succeeds
- [ ] No secrets, API keys, or personal data committed
- [ ] Docs/README updated if behavior or setup changed
- [ ] Clear PR description (what changed, why, how to test)

## Adding a new AI tool

A "tool" is a user-facing AI feature under `/tools/<slug>`.

1. **Seed it** in `backend/init_db.py` (name, slug, category, `is_premium`, `is_implemented`).
2. **Backend logic** — add a method to `tools/ai_service.py` and a view in `tools/views.py`; route it in `tools/urls.py`.
3. **Frontend** — create a component in `frontend/src/components/tools/` and register its slug in `frontend/src/pages/ToolPage.tsx`.
4. Include loading/error states and export/copy where relevant.

## Adding a new agent tool (MCP)

Agent tools are the functions an AI agent can call. They live in `backend/agents/tool_bindings.py`.

1. Add a `@register_tool(...)` decorator with a **name**, a clear **description** (the model reads this to decide when to call it), a JSON-schema for `parameters`, `category`, and `is_premium`.
2. Implement the handler — typically a thin wrapper over `AIService` or another service, with a **typed signature** (FastMCP infers the MCP schema from it).
3. That's it — the tool flows automatically into the in-process FastMCP server (`agents/mcp_server.py`) and becomes selectable when creating an agent. Add a test in `agents/tests/`.

## Reporting bugs & requesting features

Open a [GitHub issue](https://github.com/etisamhaq/Montlify/issues) with:
- **Bugs:** steps to reproduce, expected vs actual, environment, logs/screenshots.
- **Features:** the problem you're solving and a proposed approach.

## Security

**Do not** report security vulnerabilities in public issues. Follow [SECURITY.md](SECURITY.md) — email **montlify.tech@gmail.com**.

---

Thanks for helping make Montlify better! 💜
