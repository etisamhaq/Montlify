import uuid
from django.conf import settings
from django.db import models


class AgentWorkflowTemplate(models.Model):
    TEMPLATE_TYPES = (
        ('content_repurpose', 'Content Repurpose'),
        ('revenue_ops', 'Revenue Operations'),
        ('seo_execution', 'SEO Execution'),
        ('custom', 'Custom'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    description = models.TextField(blank=True)
    template_type = models.CharField(max_length=50, choices=TEMPLATE_TYPES, default='custom')
    version = models.PositiveIntegerField(default=1)

    definition_json = models.JSONField(default=dict)
    default_config_json = models.JSONField(default=dict, blank=True)

    is_public = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_agent_templates',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'agent_workflow_templates'
        ordering = ['template_type', 'name', '-version']
        indexes = [
            models.Index(fields=['slug'], name='ag_wf_tpl_slug_idx'),
            models.Index(fields=['template_type', 'is_active'], name='ag_wf_tpl_type_act_idx'),
            models.Index(fields=['is_public', 'is_active'], name='ag_wf_tpl_pub_act_idx'),
        ]

    def __str__(self):
        return f"{self.name} v{self.version}"


class AgentWorkflowTemplateVersion(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    template = models.ForeignKey(
        AgentWorkflowTemplate,
        on_delete=models.CASCADE,
        related_name='versions',
    )
    version_number = models.PositiveIntegerField()
    snapshot_json = models.JSONField(default=dict)
    change_note = models.CharField(max_length=255, blank=True)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='agent_template_versions',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'agent_workflow_template_versions'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['template', '-created_at'], name='ag_tpl_ver_tpl_created_idx'),
            models.Index(fields=['template', 'version_number'], name='ag_tpl_ver_tpl_ver_idx'),
        ]
        unique_together = [('template', 'version_number')]

    def __str__(self):
        return f"{self.template.slug}@v{self.version_number}"


class AgentWorkflowTrigger(models.Model):
    TRIGGER_TYPE_CHOICES = (
        ('webhook', 'Webhook'),
        ('schedule', 'Schedule'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    template = models.ForeignKey(
        AgentWorkflowTemplate,
        on_delete=models.CASCADE,
        related_name='triggers',
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='agent_workflow_triggers',
    )

    name = models.CharField(max_length=200)
    trigger_type = models.CharField(max_length=20, choices=TRIGGER_TYPE_CHOICES)
    is_active = models.BooleanField(default=True)

    webhook_key = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    webhook_secret = models.CharField(max_length=255, blank=True)

    schedule_every_minutes = models.PositiveIntegerField(null=True, blank=True)
    input_defaults_json = models.JSONField(default=dict, blank=True)

    last_triggered_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'agent_workflow_triggers'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['owner', '-created_at'], name='ag_trg_owner_created_idx'),
            models.Index(fields=['trigger_type', 'is_active'], name='ag_trg_type_active_idx'),
            models.Index(fields=['template', '-created_at'], name='ag_trg_tpl_created_idx'),
        ]

    def __str__(self):
        return f"{self.name} ({self.trigger_type})"


class AgentWorkflowRun(models.Model):
    STATUS_CHOICES = (
        ('queued', 'Queued'),
        ('running', 'Running'),
        ('waiting_approval', 'Waiting Approval'),
        ('succeeded', 'Succeeded'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    )

    TRIGGER_CHOICES = (
        ('manual', 'Manual'),
        ('schedule', 'Schedule'),
        ('api', 'API'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    template = models.ForeignKey(
        AgentWorkflowTemplate,
        on_delete=models.PROTECT,
        related_name='runs',
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='queued')
    trigger_type = models.CharField(max_length=20, choices=TRIGGER_CHOICES, default='manual')

    input_payload_json = models.JSONField(default=dict)
    output_payload_json = models.JSONField(default=dict, blank=True)

    error_summary = models.TextField(blank=True)
    run_context_json = models.JSONField(default=dict, blank=True)

    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    duration_ms = models.PositiveIntegerField(default=0)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='agent_workflow_runs',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'agent_workflow_runs'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['created_by', '-created_at'], name='ag_wf_run_user_created_idx'),
            models.Index(fields=['status', '-created_at'], name='ag_wf_run_status_created_ix'),
            models.Index(fields=['template', '-created_at'], name='ag_wf_run_tpl_created_idx'),
        ]

    def __str__(self):
        return f"{self.template.slug} [{self.status}]"


class AgentWorkflowStepRun(models.Model):
    STEP_STATUS_CHOICES = (
        ('queued', 'Queued'),
        ('running', 'Running'),
        ('succeeded', 'Succeeded'),
        ('failed', 'Failed'),
        ('skipped', 'Skipped'),
        ('awaiting_approval', 'Awaiting Approval'),
    )

    STEP_TYPE_CHOICES = (
        ('llm', 'LLM'),
        ('tool', 'Tool'),
        ('api_call', 'API Call'),
        ('transform', 'Transform'),
        ('approval', 'Approval'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    run = models.ForeignKey(
        AgentWorkflowRun,
        on_delete=models.CASCADE,
        related_name='step_runs',
    )
    step_key = models.CharField(max_length=200)
    step_type = models.CharField(max_length=20, choices=STEP_TYPE_CHOICES, default='tool')
    status = models.CharField(max_length=20, choices=STEP_STATUS_CHOICES, default='queued')

    input_json = models.JSONField(default=dict, blank=True)
    output_json = models.JSONField(default=dict, blank=True)

    model_used = models.CharField(max_length=100, blank=True)
    prompt_version = models.CharField(max_length=50, blank=True)

    tokens_input = models.PositiveIntegerField(default=0)
    tokens_output = models.PositiveIntegerField(default=0)
    latency_ms = models.PositiveIntegerField(default=0)

    retry_count = models.PositiveIntegerField(default=0)
    error_message = models.TextField(blank=True)

    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'agent_workflow_step_runs'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['run', 'created_at'], name='ag_wf_step_run_created_idx'),
            models.Index(fields=['step_key'], name='ag_wf_step_key_idx'),
            models.Index(fields=['status', '-created_at'], name='ag_wf_step_status_creat_ix'),
        ]
        unique_together = [('run', 'step_key')]

    def __str__(self):
        return f"{self.run_id}:{self.step_key} ({self.status})"


class AgentWorkflowApproval(models.Model):
    APPROVAL_STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    run = models.ForeignKey(
        AgentWorkflowRun,
        on_delete=models.CASCADE,
        related_name='approvals',
    )
    step_run = models.ForeignKey(
        AgentWorkflowStepRun,
        on_delete=models.CASCADE,
        related_name='approvals',
    )
    status = models.CharField(max_length=20, choices=APPROVAL_STATUS_CHOICES, default='pending')

    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='agent_approvals_requested',
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='agent_approvals_reviewed',
    )
    review_notes = models.TextField(blank=True)

    requested_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'agent_workflow_approvals'
        ordering = ['-requested_at']
        indexes = [
            models.Index(fields=['run', '-requested_at'], name='ag_wf_appr_run_req_idx'),
            models.Index(fields=['status', '-requested_at'], name='ag_wf_appr_status_req_idx'),
        ]

    def __str__(self):
        return f"approval:{self.step_run.step_key} ({self.status})"


class AgentMemory(models.Model):
    OWNER_TYPE_CHOICES = (
        ('user', 'User'),
        ('workspace', 'Workspace'),
    )

    MEMORY_TYPE_CHOICES = (
        ('brand_voice', 'Brand Voice'),
        ('sales_policy', 'Sales Policy'),
        ('seo_rules', 'SEO Rules'),
        ('custom', 'Custom'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner_type = models.CharField(max_length=20, choices=OWNER_TYPE_CHOICES, default='user')
    owner_id = models.UUIDField()

    memory_type = models.CharField(max_length=30, choices=MEMORY_TYPE_CHOICES, default='custom')
    key = models.CharField(max_length=200)
    value_json = models.JSONField(default=dict)

    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='agent_memories',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'agent_memories'
        ordering = ['memory_type', 'key']
        indexes = [
            models.Index(fields=['owner_type', 'owner_id'], name='ag_mem_owner_idx'),
            models.Index(fields=['memory_type', 'is_active'], name='ag_mem_type_active_idx'),
            models.Index(fields=['created_by', '-created_at'], name='ag_mem_user_created_idx'),
        ]
        unique_together = [('owner_type', 'owner_id', 'memory_type', 'key')]

    def __str__(self):
        return f"{self.owner_type}:{self.owner_id}:{self.memory_type}:{self.key}"


class AgentRunMetric(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    run = models.OneToOneField(
        AgentWorkflowRun,
        on_delete=models.CASCADE,
        related_name='metrics',
    )

    total_tokens = models.PositiveIntegerField(default=0)
    estimated_cost_usd = models.DecimalField(max_digits=10, decimal_places=6, default=0)

    steps_total = models.PositiveIntegerField(default=0)
    steps_failed = models.PositiveIntegerField(default=0)
    steps_retried = models.PositiveIntegerField(default=0)

    quality_score = models.FloatField(null=True, blank=True)
    roi_proxy_json = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'agent_run_metrics'
        indexes = [
            models.Index(fields=['created_at'], name='ag_metric_created_idx'),
        ]

    def __str__(self):
        return f"metrics:{self.run_id}"


class AgentConnectorAccount(models.Model):
    PROVIDER_CHOICES = (
        ('hubspot', 'HubSpot'),
        ('pipedrive', 'Pipedrive'),
        ('gmail', 'Gmail'),
        ('outlook', 'Outlook'),
        ('google_calendar', 'Google Calendar'),
        ('custom_api', 'Custom API'),
    )

    STATUS_CHOICES = (
        ('connected', 'Connected'),
        ('expired', 'Expired'),
        ('error', 'Error'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='agent_connector_accounts',
    )
    provider = models.CharField(max_length=50, choices=PROVIDER_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='connected')

    external_account_id = models.CharField(max_length=200, blank=True)
    base_url = models.URLField(max_length=500, blank=True)
    scopes_json = models.JSONField(default=list, blank=True)

    encrypted_tokens_json = models.TextField(blank=True)
    metadata_json = models.JSONField(default=dict, blank=True)

    last_sync_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'agent_connector_accounts'
        ordering = ['provider', '-created_at']
        indexes = [
            models.Index(fields=['user', 'provider'], name='ag_conn_user_provider_idx'),
            models.Index(fields=['status', '-updated_at'], name='ag_conn_status_upd_idx'),
        ]

    def __str__(self):
        return f"{self.user_id}:{self.provider}"


class AgentExternalAction(models.Model):
    STATUS_CHOICES = (
        ('queued', 'Queued'),
        ('succeeded', 'Succeeded'),
        ('failed', 'Failed'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    run = models.ForeignKey(
        AgentWorkflowRun,
        on_delete=models.CASCADE,
        related_name='external_actions',
    )
    step_run = models.ForeignKey(
        AgentWorkflowStepRun,
        on_delete=models.CASCADE,
        related_name='external_actions',
    )

    provider = models.CharField(max_length=50)
    action_type = models.CharField(max_length=100)
    request_json = models.JSONField(default=dict)
    response_json = models.JSONField(default=dict, blank=True)

    idempotency_key = models.CharField(max_length=255, unique=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='queued')
    error_message = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'agent_external_actions'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['run', '-created_at'], name='ag_ext_run_created_idx'),
            models.Index(fields=['provider', '-created_at'], name='ag_ext_provider_created_ix'),
        ]

    def __str__(self):
        return f"{self.provider}:{self.action_type} ({self.status})"


class AgentReliabilityAlert(models.Model):
    ALERT_TYPES = (
        ('failed_run_ratio', 'Failed Run Ratio'),
        ('trigger_dispatch_failure', 'Trigger Dispatch Failure'),
        ('schedule_trigger_stalled', 'Schedule Trigger Stalled'),
        ('connector_auth_failure', 'Connector Auth Failure'),
    )

    SEVERITY_CHOICES = (
        ('info', 'Info'),
        ('warning', 'Warning'),
        ('critical', 'Critical'),
    )

    STATUS_CHOICES = (
        ('open', 'Open'),
        ('resolved', 'Resolved'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    dedupe_key = models.CharField(max_length=255, unique=True)
    alert_type = models.CharField(max_length=40, choices=ALERT_TYPES)
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default='warning')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    message = models.TextField()

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='agent_reliability_alerts',
        null=True,
        blank=True,
    )
    trigger = models.ForeignKey(
        AgentWorkflowTrigger,
        on_delete=models.SET_NULL,
        related_name='alerts',
        null=True,
        blank=True,
    )
    run = models.ForeignKey(
        AgentWorkflowRun,
        on_delete=models.SET_NULL,
        related_name='alerts',
        null=True,
        blank=True,
    )

    context_json = models.JSONField(default=dict, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'agent_reliability_alerts'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at'], name='ag_alert_status_created_idx'),
            models.Index(fields=['alert_type', '-created_at'], name='ag_alert_type_created_idx'),
            models.Index(fields=['user', '-created_at'], name='ag_alert_user_created_idx'),
        ]

    def __str__(self):
        return f"{self.alert_type}:{self.status}"
