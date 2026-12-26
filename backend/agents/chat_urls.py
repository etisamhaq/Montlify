"""URL routes for the chat-runtime surface.

Mounted under ``/api/agents/chat/`` from :mod:`agents.urls`. Keeps the chat
runtime endpoints (agents, conversations, runs, streaming, ratings, workflows)
under one prefix.
"""

from django.urls import path

from . import chat_views as v
from .personal import views as pv

app_name = 'agents-chat'

urlpatterns = [
    # Agents (user-defined persona + toolset)
    path('agents/', v.AgentListCreateView.as_view(), name='agent-list'),
    path('usage/', v.AgentUsageView.as_view(), name='agent-usage'),
    path('agents/<uuid:pk>/', v.AgentDetailView.as_view(), name='agent-detail'),
    path('agents/import/', v.AgentImportView.as_view(), name='agent-import'),
    path('agents/<uuid:pk>/export/', v.AgentExportView.as_view(), name='agent-export'),

    # Conversations
    path('conversations/', v.ConversationListCreateView.as_view(), name='conversation-list'),
    path('conversations/<uuid:pk>/', v.ConversationDetailView.as_view(), name='conversation-detail'),
    path(
        'conversations/<uuid:conversation_id>/runs/',
        v.ConversationRunsView.as_view(),
        name='conversation-runs',
    ),

    # Runs (audit trail of one-turn agent runs)
    path('runs/', v.RunListView.as_view(), name='run-list'),
    path('runs/<uuid:pk>/', v.RunDetailView.as_view(), name='run-detail'),

    # Tool catalogue (function-calling registry, not the marketplace tools)
    path('tools/', v.ToolCatalogueView.as_view(), name='tool-catalogue'),

    # Workflows (YAML pipelines)
    path('workflows/', v.WorkflowListView.as_view(), name='workflow-list'),
    path('workflows/<slug:slug>/', v.WorkflowDetailView.as_view(), name='workflow-detail'),
    path('workflows/<slug:slug>/run/', v.stream_workflow, name='workflow-run'),
    path('workflow-runs/', v.WorkflowRunListView.as_view(), name='workflow-run-list'),
    path('workflow-runs/<uuid:pk>/', v.WorkflowRunDetailView.as_view(), name='workflow-run-detail'),

    # Ratings (thumbs up/down)
    path('ratings/', v.RatingListCreateView.as_view(), name='rating-list'),

    # Approvals (risky tool calls wait for the user's OK)
    path('approvals/', v.ApprovalListView.as_view(), name='approval-list'),
    path('approvals/<uuid:pk>/', v.ApprovalDecisionView.as_view(), name='approval-decide'),

    # Streaming (SSE) — long-lived; nginx has a dedicated location block.
    # Memory (#23)
    path('memory/', pv.MemoryListView.as_view(), name='memory-list'),
    path('memory/settings/', pv.MemorySettingsView.as_view(), name='memory-settings'),
    path('memory/clear/', pv.MemoryClearView.as_view(), name='memory-clear'),
    path('memory/export/', pv.MemoryExportView.as_view(), name='memory-export'),
    path('memory/import/', pv.MemoryImportView.as_view(), name='memory-import'),
    path('memory/<uuid:pk>/', pv.MemoryDetailView.as_view(), name='memory-detail'),
    # My Files (#25)
    path('files/', pv.FileListView.as_view(), name='file-list'),
    path('files/search/', pv.FileSearchView.as_view(), name='file-search'),
    path('files/<uuid:pk>/', pv.FileDetailView.as_view(), name='file-detail'),
    # Routines (#27)
    path('routines/', pv.RoutineListView.as_view(), name='routine-list'),
    path('routines/<uuid:pk>/', pv.RoutineDetailView.as_view(), name='routine-detail'),
    path('routines/<uuid:pk>/run/', pv.RoutineRunNowView.as_view(), name='routine-run'),
    # Connected accounts (#26)
    path('connections/', pv.ConnectionListView.as_view(), name='connection-list'),
    path('connections/google/start/', pv.GoogleConnectStartView.as_view(), name='google-connect-start'),
    path('connections/google/callback/', pv.GoogleConnectCallbackView.as_view(), name='google-connect-callback'),
    path('connections/google/', pv.GoogleDisconnectView.as_view(), name='google-disconnect'),
    path('stream/', v.stream_chat, name='stream-chat'),
    path('runs/<uuid:pk>/resume/', v.stream_resume, name='run-resume'),
]
