from django.urls import path
from . import views

app_name = 'agents'

urlpatterns = [
    path('templates/', views.AgentTemplateListView.as_view(), name='template-list'),
    path('templates/<slug:slug>/', views.AgentTemplateDetailView.as_view(), name='template-detail'),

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

    path('dashboard/', views.AgentDashboardView.as_view(), name='dashboard'),
]
