from rest_framework import serializers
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


class AgentWorkflowTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentWorkflowTemplate
        fields = [
            'id', 'name', 'slug', 'description', 'template_type', 'version',
            'definition_json', 'default_config_json', 'is_public', 'is_active',
            'created_at', 'updated_at',
        ]


class AgentWorkflowTemplateListSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentWorkflowTemplate
        fields = [
            'id', 'name', 'slug', 'description', 'template_type', 'version',
            'is_public', 'is_active', 'updated_at',
        ]


class AgentWorkflowStepRunSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentWorkflowStepRun
        fields = [
            'id', 'step_key', 'step_type', 'status',
            'input_json', 'output_json', 'model_used', 'prompt_version',
            'tokens_input', 'tokens_output', 'latency_ms', 'retry_count',
            'error_message', 'started_at', 'finished_at', 'created_at',
        ]


class AgentRunMetricSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentRunMetric
        fields = [
            'total_tokens', 'estimated_cost_usd', 'steps_total',
            'steps_failed', 'steps_retried', 'quality_score', 'roi_proxy_json',
            'created_at',
        ]


class AgentWorkflowApprovalSerializer(serializers.ModelSerializer):
    step_key = serializers.CharField(source='step_run.step_key', read_only=True)

    class Meta:
        model = AgentWorkflowApproval
        fields = [
            'id', 'run', 'step_run', 'step_key', 'status',
            'review_notes', 'requested_at', 'reviewed_at',
        ]
        read_only_fields = ['requested_at', 'reviewed_at']


class AgentWorkflowRunSerializer(serializers.ModelSerializer):
    template_slug = serializers.CharField(source='template.slug', read_only=True)
    step_runs = AgentWorkflowStepRunSerializer(many=True, read_only=True)
    approvals = AgentWorkflowApprovalSerializer(many=True, read_only=True)
    metrics = AgentRunMetricSerializer(read_only=True)

    class Meta:
        model = AgentWorkflowRun
        fields = [
            'id', 'template', 'template_slug', 'status', 'trigger_type',
            'input_payload_json', 'output_payload_json', 'error_summary',
            'run_context_json', 'started_at', 'finished_at', 'duration_ms',
            'created_at', 'updated_at', 'step_runs', 'approvals', 'metrics',
        ]
        read_only_fields = [
            'status', 'output_payload_json', 'error_summary', 'run_context_json',
            'started_at', 'finished_at', 'duration_ms', 'created_at', 'updated_at',
        ]


class AgentWorkflowRunCreateSerializer(serializers.Serializer):
    template_slug = serializers.CharField(max_length=200)
    trigger_type = serializers.ChoiceField(choices=['manual', 'schedule', 'api'], default='manual')
    input_payload_json = serializers.JSONField(required=False, default=dict)


class AgentWorkflowRunListSerializer(serializers.ModelSerializer):
    template_slug = serializers.CharField(source='template.slug', read_only=True)
    created_by_email = serializers.EmailField(source='created_by.email', read_only=True)

    class Meta:
        model = AgentWorkflowRun
        fields = [
            'id', 'template_slug', 'status', 'trigger_type',
            'created_by_email', 'created_at', 'started_at', 'finished_at', 'duration_ms',
        ]


class AgentApprovalDecisionSerializer(serializers.Serializer):
    review_notes = serializers.CharField(required=False, allow_blank=True, default='')


class AgentMemorySerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentMemory
        fields = [
            'id', 'owner_type', 'owner_id', 'memory_type', 'key', 'value_json',
            'is_active', 'created_at', 'updated_at',
        ]
        read_only_fields = ['created_at', 'updated_at']


class AgentConnectorAccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentConnectorAccount
        fields = [
            'id', 'provider', 'status', 'external_account_id', 'base_url',
            'scopes_json', 'metadata_json', 'last_sync_at', 'created_at', 'updated_at',
        ]
        read_only_fields = ['status', 'last_sync_at', 'created_at', 'updated_at']


class AgentConnectorUpsertSerializer(serializers.Serializer):
    provider = serializers.ChoiceField(choices=[
        'hubspot', 'pipedrive', 'gmail', 'outlook', 'google_calendar', 'custom_api'
    ])
    external_account_id = serializers.CharField(required=False, allow_blank=True)
    base_url = serializers.URLField(required=False)
    token = serializers.CharField(required=False, allow_blank=True)
    refresh_token = serializers.CharField(required=False, allow_blank=True)
    scopes = serializers.ListField(child=serializers.CharField(), required=False, default=list)
    metadata = serializers.JSONField(required=False, default=dict)


class AgentExternalActionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentExternalAction
        fields = [
            'id', 'provider', 'action_type', 'request_json', 'response_json',
            'status', 'error_message', 'created_at',
        ]


class AgentDashboardSerializer(serializers.Serializer):
    total_runs = serializers.IntegerField()
    success_runs = serializers.IntegerField()
    failed_runs = serializers.IntegerField()
    avg_duration_ms = serializers.FloatField()
    total_tokens = serializers.IntegerField()
    estimated_cost_usd = serializers.FloatField()
    pending_approvals = serializers.IntegerField()
