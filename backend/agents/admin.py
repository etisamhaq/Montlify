from django.contrib import admin
from .models import (
    AgentWorkflowTemplate,
    AgentWorkflowRun,
    AgentWorkflowStepRun,
    AgentWorkflowApproval,
    AgentMemory,
    AgentRunMetric,
    AgentConnectorAccount,
    AgentExternalAction,
)


@admin.register(AgentWorkflowTemplate)
class AgentWorkflowTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'template_type', 'version', 'is_public', 'is_active', 'updated_at')
    list_filter = ('template_type', 'is_public', 'is_active')
    search_fields = ('name', 'slug', 'description')


class AgentWorkflowStepRunInline(admin.TabularInline):
    model = AgentWorkflowStepRun
    extra = 0
    readonly_fields = ('step_key', 'step_type', 'status', 'retry_count', 'latency_ms', 'started_at', 'finished_at')


@admin.register(AgentWorkflowRun)
class AgentWorkflowRunAdmin(admin.ModelAdmin):
    list_display = ('id', 'template', 'status', 'trigger_type', 'created_by', 'created_at', 'duration_ms')
    list_filter = ('status', 'trigger_type', 'template')
    search_fields = ('id', 'template__slug', 'created_by__email')
    inlines = [AgentWorkflowStepRunInline]


@admin.register(AgentWorkflowStepRun)
class AgentWorkflowStepRunAdmin(admin.ModelAdmin):
    list_display = ('id', 'run', 'step_key', 'step_type', 'status', 'retry_count', 'latency_ms')
    list_filter = ('step_type', 'status')
    search_fields = ('step_key', 'run__id')


@admin.register(AgentWorkflowApproval)
class AgentWorkflowApprovalAdmin(admin.ModelAdmin):
    list_display = ('id', 'run', 'step_run', 'status', 'requested_by', 'reviewed_by', 'requested_at')
    list_filter = ('status',)
    search_fields = ('run__id', 'step_run__step_key', 'requested_by__email')


@admin.register(AgentMemory)
class AgentMemoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'owner_type', 'owner_id', 'memory_type', 'key', 'is_active', 'updated_at')
    list_filter = ('owner_type', 'memory_type', 'is_active')
    search_fields = ('key',)


@admin.register(AgentRunMetric)
class AgentRunMetricAdmin(admin.ModelAdmin):
    list_display = ('run', 'total_tokens', 'estimated_cost_usd', 'steps_total', 'steps_failed', 'created_at')
    search_fields = ('run__id',)


@admin.register(AgentConnectorAccount)
class AgentConnectorAccountAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'provider', 'status', 'external_account_id', 'updated_at')
    list_filter = ('provider', 'status')
    search_fields = ('user__email', 'external_account_id')


@admin.register(AgentExternalAction)
class AgentExternalActionAdmin(admin.ModelAdmin):
    list_display = ('id', 'provider', 'action_type', 'status', 'run', 'created_at')
    list_filter = ('provider', 'status')
    search_fields = ('idempotency_key', 'run__id')
