from django.urls import include, path

app_name = 'agents'

# ─────────────────────────────────────────────────────────────────────────────
# Only the streaming chat-runtime surface is exposed.
#
# The "enterprise control plane" (workspaces / RBAC / SSO, workflow templates,
# background runs, approvals, OAuth connectors, webhook triggers, orchestration
# jobs, marketplace, SLO/trace dashboards) has been intentionally DISABLED for
# the current consumer, free-tier deployment because it:
#   * requires a dedicated Celery worker + beat that the free tier doesn't run
#     (its runs execute inline under CELERY_TASK_ALWAYS_EAGER → request timeouts
#     / OOM on 512MB),
#   * carried unresolved security issues (unauthenticated SSO assertion allowing
#     account takeover + self-elevation, SSRF via user-supplied connector URLs,
#     optional-secret webhook invocation), and
#   * shipped a non-functional/faked marketplace payment path.
#
# The code (views.py, services/workflow_engine.py, tasks.py, etc.) is left in the
# repo. To re-enable the control plane on a properly provisioned deployment,
# restore the routes below (see git history for the full list) after addressing
# those security items and adding a Celery worker.
# ─────────────────────────────────────────────────────────────────────────────

urlpatterns = [
    # Streaming chat-runtime surface (agents, conversations, runs, tools,
    # workflows, ratings, SSE streaming).
    path('chat/', include('agents.chat_urls', namespace='chat')),
]
