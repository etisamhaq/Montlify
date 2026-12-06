from django.contrib import admin
from .models import (
    Conversation,
    Message,
    AgentRun,
    AgentRunStep,
    Workflow,
    WorkflowRun,
    OutputRating,
)


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    readonly_fields = ('role', 'content', 'tool_name', 'tool_call_id', 'is_error', 'created_at')
    fields = ('role', 'content', 'tool_name', 'tool_call_id', 'is_error', 'created_at')


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'user', 'last_message_at', 'archived_at', 'updated_at')
    list_filter = ('archived_at',)
    search_fields = ('title', 'user__email')
    readonly_fields = ('id', 'created_at', 'updated_at', 'last_message_at')
    inlines = [MessageInline]


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('id', 'conversation', 'role', 'tool_name', 'is_error', 'created_at')
    list_filter = ('role', 'is_error')
    search_fields = ('conversation__id', 'tool_name', 'tool_call_id')
    readonly_fields = ('id', 'created_at')


class AgentRunStepInline(admin.TabularInline):
    model = AgentRunStep
    extra = 0
    readonly_fields = ('index', 'kind', 'tool_name', 'duration_ms', 'is_error', 'created_at')
    fields = ('index', 'kind', 'tool_name', 'duration_ms', 'is_error', 'created_at')


@admin.register(AgentRun)
class AgentRunAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'user', 'conversation', 'status', 'provider', 'model',
        'total_steps', 'total_cost_usd', 'started_at', 'finished_at',
    )
    list_filter = ('status', 'provider')
    search_fields = ('id', 'user__email', 'conversation__id')
    readonly_fields = ('id', 'started_at', 'finished_at')
    inlines = [AgentRunStepInline]


@admin.register(AgentRunStep)
class AgentRunStepAdmin(admin.ModelAdmin):
    list_display = ('id', 'run', 'index', 'kind', 'tool_name', 'duration_ms', 'is_error', 'created_at')
    list_filter = ('kind', 'is_error')
    search_fields = ('run__id', 'tool_name')


@admin.register(Workflow)
class WorkflowAdmin(admin.ModelAdmin):
    list_display = ('slug', 'name', 'is_builtin', 'is_premium', 'is_active', 'owner', 'updated_at')
    list_filter = ('is_builtin', 'is_premium', 'is_active')
    search_fields = ('slug', 'name')
    readonly_fields = ('id', 'created_at', 'updated_at')


@admin.register(WorkflowRun)
class WorkflowRunAdmin(admin.ModelAdmin):
    list_display = ('id', 'workflow', 'user', 'status', 'progress', 'started_at', 'finished_at')
    list_filter = ('status',)
    search_fields = ('id', 'workflow__slug', 'user__email')
    readonly_fields = ('id', 'started_at', 'finished_at')


@admin.register(OutputRating)
class OutputRatingAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'message', 'rating', 'created_at', 'updated_at')
    list_filter = ('rating',)
    search_fields = ('user__email', 'message__id')
    readonly_fields = ('id', 'created_at', 'updated_at')
