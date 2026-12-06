# Montlify Documentation

Start with **Concepts**, then go to the guide for the part you're working on.

## Guides

| Doc | What's inside |
|---|---|
| [CONCEPTS.md](CONCEPTS.md) | The key ideas in the codebase: tools, quotas, AI layers, agents, MCP, sessions, roles, plans, payments, ... |
| [ARCHITECTURE.md](ARCHITECTURE.md) | System diagram, backend apps, request lifecycles, security model |
| [BACKEND.md](BACKEND.md) | Django apps, models, key modules, middleware, Celery, commands |
| [FRONTEND.md](FRONTEND.md) | React structure, routing, session handling, permissions in the UI |
| [API_REFERENCE.md](API_REFERENCE.md) | Every API endpoint, grouped by app, with access rules |
| [AI_AND_LLM.md](AI_AND_LLM.md) | AIService, key pool, LLM router, agent tools, history, web search, costs |
| [AGENTS.md](AGENTS.md) | Deep dive into the agent system (SSE protocol, workflows, extending) |
| [AUTH_AND_RBAC.md](AUTH_AND_RBAC.md) | Sessions, roles & permissions, plans, 2FA, audit log, admin hardening |
| [CONFIGURATION.md](CONFIGURATION.md) | All environment variables with defaults |
| [DEVELOPMENT.md](DEVELOPMENT.md) | Local setup, tests, conventions, how-to recipes |
| [HOSTING.md](HOSTING.md) | Current production (Vercel + Render + Supabase), deploy flow, env checklist |
| [DEPLOYMENT.md](DEPLOYMENT.md) | Self-hosting on a VPS with Docker + Nginx |
| [POLAR_INTEGRATION.md](POLAR_INTEGRATION.md) | Payment setup with Polar |
| [README_AI_SETUP.md](README_AI_SETUP.md) | Getting a Groq key and configuring AI |
| [TROUBLESHOOTING.md](TROUBLESHOOTING.md) | Known errors and their fixes |

## Archive

[`archive/`](archive/) holds older planning and implementation notes, kept for
history. They describe removed or disabled features (such as the enterprise
agent control plane) or targets rather than the current code. Use the guides
above when they disagree.

| Doc | Status |
|---|---|
| [CODEBASE_STRUCTURE.md](archive/CODEBASE_STRUCTURE.md) | Early structure overview (superseded by BACKEND/FRONTEND) |
| [AGENT_ROADMAP_STATUS.md](archive/AGENT_ROADMAP_STATUS.md) | Roadmap for the enterprise control plane (removed; code on the `archive/agent-control-plane` branch) |
| [AGENTS_PLATFORM.md](archive/AGENTS_PLATFORM.md) | Original design notes for that control plane |
| [VIDEO_CHAT_IMPLEMENTATION.md](archive/VIDEO_CHAT_IMPLEMENTATION.md) | Video Chat tool, disabled on the hosted tier |
| [YOUTUBE_DOWNLOAD_NOTES.md](archive/YOUTUBE_DOWNLOAD_NOTES.md) | Notes on YouTube 403 errors in the video downloader |
| [PRODUCTION_CHECKLIST.md](archive/PRODUCTION_CHECKLIST.md) | Early feature checklist |
| [SCALING_STRATEGY.md](archive/SCALING_STRATEGY.md), [SCALING_IMPLEMENTATION.md](archive/SCALING_IMPLEMENTATION.md) | Growth and scaling plans |
| [fix_polar_token.md](archive/fix_polar_token.md) | One-off Polar token fix |
