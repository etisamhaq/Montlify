# Agents Platform (Production Architecture)

This document describes the new `agents` domain added to Montlify.


## Stack

- Django + DRF APIs
- Celery async execution
- LangGraph orchestration (with safe sequential fallback)
- Existing Montlify AI services and tool integrations
- Connector token encryption via Fernet (`cryptography`)


## Data Model

Tables:

- `agent_workflow_templates`
- `agent_workflow_runs`
- `agent_workflow_step_runs`
- `agent_workflow_approvals`
- `agent_memories`
- `agent_run_metrics`
- `agent_connector_accounts`
- `agent_external_actions`


## API Surface

Base prefix: `/api/agents/`

- `GET /templates/`
- `GET /templates/<slug>/`
- `GET /runs/`
- `POST /runs/`
- `GET /runs/<id>/`
- `POST /runs/<run_id>/cancel/`
- `GET /approvals/`
- `POST /approvals/<approval_id>/approve/`
- `POST /approvals/<approval_id>/reject/`
- `GET /memory/`
- `POST /memory/`
- `GET/PATCH/DELETE /memory/<id>/`
- `GET /connectors/`
- `POST /connectors/`
- `DELETE /connectors/<id>/`
- `GET /dashboard/`


## Default Templates

Seeded templates:

1. Content Repurposing Agent
2. Revenue Ops Follow-up Agent
3. SEO Execution Agent


## Operational Notes

- Workflow runs are started asynchronously via `execute_agent_workflow_run` Celery task.
- Approval-gated steps set run status to `waiting_approval`.
- Approval triggers resume task `resume_agent_workflow_after_approval`.
- All external actions are idempotent via `idempotency_key`.
- Connector tokens are encrypted at rest.
- Guardrails enforced at runtime:
  - max steps per workflow via `AGENT_MAX_STEPS_PER_RUN`
  - per-run timeout via `AGENT_DEFAULT_TIMEOUT_SECONDS` (optional smaller per-run override with `input_payload_json.timeout_seconds`)
  - mid-run cancellation is respected before each step execution.
