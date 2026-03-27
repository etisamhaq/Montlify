from celery import shared_task
from datetime import datetime, timedelta
from django.conf import settings
from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone

from agents.models import (
    AgentWorkflowRun,
    AgentWorkflowApproval,
    AgentWorkflowTrigger,
    AgentConnectorAccount,
    AgentReliabilityAlert,
)
from agents.services.workflow_engine import WorkflowEngine


def _create_run_from_trigger(
    trigger: AgentWorkflowTrigger,
    payload: dict | None = None,
    trigger_source: str = 'api',
) -> AgentWorkflowRun:
    merged_payload = {
        **(trigger.input_defaults_json or {}),
        **(payload or {}),
    }

    run = AgentWorkflowRun.objects.create(
        template=trigger.template,
        created_by=trigger.owner,
        trigger_type='schedule' if trigger_source == 'schedule' else 'api',
        input_payload_json=merged_payload,
        run_context_json={
            'trigger_id': str(trigger.id),
            'trigger_type': trigger.trigger_type,
            'trigger_source': trigger_source,
            'requested_at': timezone.now().isoformat(),
        },
    )

    trigger.last_triggered_at = timezone.now()
    trigger.save(update_fields=['last_triggered_at', 'updated_at'])

    return run


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={'max_retries': 3})
def execute_agent_workflow_run(self, run_id: str):
    run = AgentWorkflowRun.objects.select_related('template', 'created_by').get(id=run_id)
    engine = WorkflowEngine(run)
    result = engine.execute()
    return {
        'run_id': str(run.id),
        'status': run.status,
        'errors': result.get('errors', []),
    }


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={'max_retries': 3})
def resume_agent_workflow_after_approval(self, approval_id: str):
    approval = AgentWorkflowApproval.objects.select_related('run').get(id=approval_id)
    run = approval.run
    with transaction.atomic():
        result = WorkflowEngine.resume_after_approval(run)
    return {
        'run_id': str(run.id),
        'status': run.status,
        'errors': result.get('errors', []),
    }


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={'max_retries': 3})
def dispatch_agent_trigger(self, trigger_id: str, payload: dict | None = None, trigger_source: str = 'api'):
    try:
        trigger = AgentWorkflowTrigger.objects.select_related('template', 'owner').get(id=trigger_id)
        if not trigger.is_active or not trigger.template.is_active:
            return {'trigger_id': trigger_id, 'queued': False, 'reason': 'inactive'}

        run = _create_run_from_trigger(trigger, payload=payload, trigger_source=trigger_source)
        execute_agent_workflow_run.delay(str(run.id))
        return {'trigger_id': trigger_id, 'run_id': str(run.id), 'queued': True}
    except Exception as exc:
        AgentReliabilityAlert.objects.update_or_create(
            dedupe_key=f"trigger_dispatch_failure:{trigger_id}",
            defaults={
                'alert_type': 'trigger_dispatch_failure',
                'severity': 'critical',
                'status': 'open',
                'message': f'Trigger dispatch failed for trigger={trigger_id}: {exc}',
                'context_json': {
                    'trigger_id': trigger_id,
                    'error': str(exc),
                },
            }
        )
        raise


@shared_task(bind=True)
def scan_scheduled_agent_triggers(self):
    now = timezone.now()
    candidates = AgentWorkflowTrigger.objects.filter(
        trigger_type='schedule',
        is_active=True,
        template__is_active=True,
        schedule_every_minutes__isnull=False,
    ).select_related('template', 'owner')

    dispatched = 0
    for trigger in candidates:
        every_minutes = trigger.schedule_every_minutes or 0
        if every_minutes <= 0:
            continue

        if trigger.last_triggered_at:
            elapsed = (now - trigger.last_triggered_at).total_seconds()
            if elapsed < (every_minutes * 60):
                continue

        run = _create_run_from_trigger(trigger, payload=None, trigger_source='schedule')
        execute_agent_workflow_run.delay(str(run.id))
        dispatched += 1

    return {'dispatched': dispatched}


@shared_task(bind=True)
def check_agent_connector_health(self):
    now = timezone.now()
    checked = 0
    expired = 0
    refreshed = 0

    connectors = AgentConnectorAccount.objects.filter(status='connected').only(
        'id', 'provider', 'metadata_json', 'status', 'updated_at', 'last_sync_at'
    )

    for connector in connectors:
        checked += 1
        metadata = connector.metadata_json or {}
        expires_at = metadata.get('access_token_expires_at')
        refresh_token_present = bool(metadata.get('refresh_token_present'))

        if not expires_at:
            continue

        try:
            expiry_dt = datetime.fromisoformat(expires_at)
            if timezone.is_naive(expiry_dt):
                expiry_dt = timezone.make_aware(expiry_dt)
        except Exception:
            continue

        if expiry_dt > now:
            continue

        if refresh_token_present:
            # Placeholder refresh strategy for providers until full OAuth integrations are connected.
            metadata['access_token_expires_at'] = (now + timedelta(hours=1)).isoformat()
            connector.metadata_json = metadata
            connector.last_sync_at = now
            connector.status = 'connected'
            connector.save(update_fields=['metadata_json', 'last_sync_at', 'status', 'updated_at'])
            refreshed += 1
        else:
            connector.status = 'expired'
            connector.save(update_fields=['status', 'updated_at'])
            expired += 1

    return {
        'checked': checked,
        'expired': expired,
        'refreshed': refreshed,
    }


@shared_task(bind=True)
def evaluate_agent_reliability_alerts(self):
    now = timezone.now()
    lookback_minutes = int(getattr(settings, 'AGENT_ALERT_LOOKBACK_MINUTES', 60))
    min_runs = int(getattr(settings, 'AGENT_ALERT_MIN_RUNS', 10))
    failed_ratio_threshold = float(getattr(settings, 'AGENT_ALERT_FAILED_RUN_RATIO', 0.30))
    lookback_start = now - timedelta(minutes=lookback_minutes)

    opened = 0
    resolved = 0

    runs = AgentWorkflowRun.objects.filter(created_at__gte=lookback_start)
    grouped = runs.values('created_by').annotate(
        total=Count('id'),
        failed=Count('id', filter=Q(status='failed')),
    )

    active_failed_ratio_keys = set()
    for bucket in grouped:
        total = bucket['total'] or 0
        if total < min_runs:
            continue
        failed = bucket['failed'] or 0
        ratio = failed / total if total else 0
        if ratio < failed_ratio_threshold:
            continue

        user_id = str(bucket['created_by'])
        dedupe_key = f'failed_run_ratio:{user_id}'
        active_failed_ratio_keys.add(dedupe_key)
        _, created = AgentReliabilityAlert.objects.update_or_create(
            dedupe_key=dedupe_key,
            defaults={
                'alert_type': 'failed_run_ratio',
                'severity': 'warning' if ratio < 0.5 else 'critical',
                'status': 'open',
                'user_id': bucket['created_by'],
                'message': f'Failed run ratio {ratio:.0%} over last {lookback_minutes} minutes ({failed}/{total}).',
                'context_json': {
                    'failed': failed,
                    'total': total,
                    'ratio': ratio,
                    'window_minutes': lookback_minutes,
                },
                'resolved_at': None,
            }
        )
        if created:
            opened += 1

    stale_triggers = AgentWorkflowTrigger.objects.filter(
        trigger_type='schedule',
        is_active=True,
        schedule_every_minutes__isnull=False,
    ).select_related('owner')

    active_stale_trigger_keys = set()
    for trigger in stale_triggers:
        every = trigger.schedule_every_minutes or 0
        if every <= 0:
            continue
        threshold_minutes = max(3 * every, 15)
        stale_cutoff = now - timedelta(minutes=threshold_minutes)
        if trigger.last_triggered_at and trigger.last_triggered_at >= stale_cutoff:
            continue

        dedupe_key = f'schedule_trigger_stalled:{trigger.id}'
        active_stale_trigger_keys.add(dedupe_key)
        _, created = AgentReliabilityAlert.objects.update_or_create(
            dedupe_key=dedupe_key,
            defaults={
                'alert_type': 'schedule_trigger_stalled',
                'severity': 'warning',
                'status': 'open',
                'user': trigger.owner,
                'trigger': trigger,
                'message': f"Scheduled trigger '{trigger.name}' appears stalled.",
                'context_json': {
                    'trigger_id': str(trigger.id),
                    'schedule_every_minutes': every,
                    'last_triggered_at': trigger.last_triggered_at.isoformat() if trigger.last_triggered_at else None,
                },
                'resolved_at': None,
            }
        )
        if created:
            opened += 1

    to_resolve = AgentReliabilityAlert.objects.filter(status='open').filter(
        Q(alert_type='failed_run_ratio') | Q(alert_type='schedule_trigger_stalled')
    )
    for alert in to_resolve:
        should_resolve = (
            (alert.alert_type == 'failed_run_ratio' and alert.dedupe_key not in active_failed_ratio_keys)
            or (alert.alert_type == 'schedule_trigger_stalled' and alert.dedupe_key not in active_stale_trigger_keys)
        )
        if should_resolve:
            alert.status = 'resolved'
            alert.resolved_at = now
            alert.save(update_fields=['status', 'resolved_at', 'updated_at'])
            resolved += 1

    return {
        'opened': opened,
        'resolved': resolved,
        'active_failed_ratio_alerts': len(active_failed_ratio_keys),
        'active_stalled_trigger_alerts': len(active_stale_trigger_keys),
    }
