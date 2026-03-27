from django.urls import path
from . import views

app_name = 'agents'

urlpatterns = [
    path('workspaces/', views.AgentWorkspaceListCreateView.as_view(), name='workspace-list-create'),
    path('workspaces/<slug:workspace_slug>/members/', views.AgentWorkspaceMembershipListCreateView.as_view(), name='workspace-members'),
    path('workspaces/<slug:workspace_slug>/policies/', views.AgentWorkspacePolicyListCreateView.as_view(), name='workspace-policies'),

    path('templates/', views.AgentTemplateListView.as_view(), name='template-list'),
    path('templates/<slug:slug>/', views.AgentTemplateDetailView.as_view(), name='template-detail'),
    path('templates/<slug:slug>/versions/', views.AgentTemplateVersionListView.as_view(), name='template-versions'),
    path('templates/<slug:slug>/rollback/<int:version_number>/', views.AgentTemplateRollbackView.as_view(), name='template-rollback'),

    path('runs/', views.AgentWorkflowRunView.as_view(), name='run-list-create'),
    path('runs/<uuid:id>/', views.AgentWorkflowRunDetailView.as_view(), name='run-detail'),
    path('runs/<uuid:run_id>/cancel/', views.AgentWorkflowRunCancelView.as_view(), name='run-cancel'),

    path('approvals/', views.AgentApprovalListView.as_view(), name='approval-list'),
    path('approvals/<uuid:approval_id>/approve/', views.AgentApprovalApproveView.as_view(), name='approval-approve'),
    path('approvals/<uuid:approval_id>/reject/', views.AgentApprovalRejectView.as_view(), name='approval-reject'),

    path('memory/', views.AgentMemoryListCreateView.as_view(), name='memory-list-create'),
    path('memory/<uuid:id>/', views.AgentMemoryDetailView.as_view(), name='memory-detail'),

    path('connectors/', views.AgentConnectorListCreateView.as_view(), name='connector-list-create'),
    path('connectors/<uuid:id>/', views.AgentConnectorDetailView.as_view(), name='connector-detail'),

    path('triggers/', views.AgentTriggerListCreateView.as_view(), name='trigger-list-create'),
    path('triggers/<uuid:id>/', views.AgentTriggerDetailView.as_view(), name='trigger-detail'),
    path('triggers/<uuid:id>/rotate-secret/', views.AgentTriggerRotateSecretView.as_view(), name='trigger-rotate-secret'),

    path('hooks/<uuid:webhook_key>/', views.AgentWebhookTriggerInvokeView.as_view(), name='hook-invoke'),

    path('alerts/', views.AgentReliabilityAlertListView.as_view(), name='alert-list'),
    path('alerts/<uuid:id>/resolve/', views.AgentReliabilityAlertResolveView.as_view(), name='alert-resolve'),

    path('orchestrations/', views.AgentOrchestrationJobListCreateView.as_view(), name='orchestration-list-create'),
    path('orchestrations/<uuid:id>/', views.AgentOrchestrationJobDetailView.as_view(), name='orchestration-detail'),
    path('orchestrations/<uuid:id>/execute/', views.AgentOrchestrationJobExecuteView.as_view(), name='orchestration-execute'),

    path('marketplace/listings/', views.AgentMarketplaceListingListCreateView.as_view(), name='marketplace-listings'),
    path('marketplace/listings/<uuid:id>/purchase/', views.AgentMarketplacePurchaseCreateView.as_view(), name='marketplace-purchase'),

    path('dashboard/', views.AgentDashboardView.as_view(), name='dashboard'),
    path('dashboard/slo/', views.AgentSLODashboardView.as_view(), name='dashboard-slo'),
    path('dashboard/traces/', views.AgentTraceDashboardView.as_view(), name='dashboard-traces'),
]
