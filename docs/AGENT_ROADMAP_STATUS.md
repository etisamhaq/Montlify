# Agent Platform Roadmap Status (Mar 27, 2026)

This document tracks implementation against the committed roadmap.

## Phase 1 (MVP, 6–8 weeks)

### 1) Agent builder basic form + template system

Status: **Partially complete**

Implemented:

- Backend custom template APIs (`POST/PATCH/DELETE /api/agents/templates/`)
- Template validation for workflow step keys and structure
- Frontend basic custom-template builder form added on Agents page

Remaining:

- Richer guided form (step type selectors, schema helpers, validation UX)
- Versioning workflow UX (clone/new version)

### 2) Run engine + approvals + run logs

Status: **Complete for MVP**

Implemented:

- Async run creation + execution
- Approval-gated steps with approve/reject flows
- Run detail timeline and status tracking
- Runtime guardrails (timeout, max-steps, cancellation checks)

### 3) 5–8 connectors

Status: **MVP baseline complete, hardening pending**

Implemented:

- Connector account framework with encrypted tokens
- Providers available: hubspot, pipedrive, gmail, outlook, google_calendar, custom_api
- External idempotent action records

Remaining:

- Real provider OAuth exchange/refresh implementations per connector
- Connector health/sync status UX

### 4) Scheduler + webhooks

Status: **Complete for MVP**

Implemented:

- Trigger model + CRUD APIs
- Webhook invoke endpoint + secret support + rotate secret
- Scheduled trigger scanner task
- Celery beat wiring for scheduled scans
- Frontend trigger creation/listing UI in Agents page

### 5) Basic billing meters

Status: **Complete for MVP baseline**

Implemented:

- Agent run metrics (tokens/cost estimates)
- Idempotent usage credit metering to `payments.UsageQuota` on terminal run completion
- Dashboard shows aggregate usage/cost signals

Remaining:

- Billing-facing dashboard card integration in Payments UI
- Tier-aware token/step rate limits

## Phase 2 (Scale + reliability, 8–12 weeks)

### Visual workflow builder (drag/drop)

Status: **Partially complete**

- Drag/drop step ordering shipped in Agents UI
- Live JSON definition editor shipped
- Save-as-new and update-selected template UX shipped
- Step-level schema controls shipped in builder (type/action/provider/input/source/config/requires_approval)
- Template diff summary shipped (added/removed/changed/reordered)
- Version bump UX shipped for template update

Remaining:

- Side-by-side structural diff viewer (full JSON diff panel)
- Collaborative locking/conflict UX for concurrent edits

### Better RAG memory + personalization

Status: **Partially complete**

- RAG-backed memory retrieval integrated into workflow run context
- LLM prompt enrichment now includes retrieved memory snippets

Remaining:

- Semantic/vector retrieval and relevance ranking
- Per-template memory policies and retrieval scoring controls

### Connector auth hardening

Status: **Partially complete**

- Encryption and connector framework done
- OAuth/token health checks and expiry handling task added

Remaining:

- Provider-specific OAuth refresh handlers
- Reauth flows and connector health dashboard UX

### Observability dashboards + alerts

Status: **Partially complete**

- Basic agent dashboard and run logs done
- Reliability alerting implemented for failed-run-ratio + trigger dispatch failures + stalled schedules

Remaining:

- SLO dashboards and trace correlation views
- Notification channels (email/slack/webhook)

## Phase 3 (12+ weeks)

### Multi-agent orchestration

Status: **Not started**

### Public marketplace + monetization

Status: **Partially complete foundation**

- Existing tools marketplace domain exists
- Agent marketplace publishing/discovery/transactions not implemented

### Enterprise controls (RBAC, SSO, policy engine)

Status: **Not started**

## Priority Order Progress

1. Agent definition + execution + monitoring — **Mostly complete (MVP)**
2. Trigger/action workflow engine — **Complete (MVP)**
3. Connector/auth framework — **Baseline complete; hardening pending**
4. Memory/RAG — **Memory CRUD baseline only**
5. Billing meters — **Baseline complete**
6. Marketplace — **Pending (agent-specific)**
7. Multi-agent delegation — **Pending**

## Next Implementation Slice (immediate)

- Add provider-specific OAuth refresh integrations
- Add vector index retrieval for memory (semantic RAG)
- Add reliability notification channels and SLO dashboards
