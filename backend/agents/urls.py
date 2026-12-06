from django.urls import include, path

app_name = 'agents'

# Only the streaming chat-runtime surface is exposed.
#
# The old "enterprise control plane" (workspaces / SSO, workflow templates,
# background runs, approvals, OAuth connectors, webhook triggers, orchestration
# jobs, marketplace, reliability dashboards) was removed from main. Its code is
# preserved on the ``archive/agent-control-plane`` branch; see that branch's
# agents/urls.py for the known security issues to fix before reviving it.
# Its database models are still defined in agents/models.py so existing tables
# keep matching their migrations.

urlpatterns = [
    # Streaming chat-runtime surface (agents, conversations, runs, tools,
    # workflows, ratings, SSE streaming).
    path('chat/', include('agents.chat_urls', namespace='chat')),
]
