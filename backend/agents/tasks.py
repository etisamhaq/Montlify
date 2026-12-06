"""Celery tasks for the agent chat runtime.

The enterprise control-plane tasks (background workflow runs, orchestration,
triggers, connector health, reliability alerts) were removed with the control
plane; they live on the ``archive/agent-control-plane`` branch.
"""
from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.db.models import Q
from django.utils import timezone


@shared_task(bind=True, name='agents.tasks.cleanup_stale_conversations')
def cleanup_stale_conversations(self, *, age_days: int | None = None):
    """Auto-archive empty / abandoned chat conversations.

    Runs daily from Celery Beat. We archive instead of deleting so users
    can recover history if they later open the archived view. Hard delete
    is reserved for the user's explicit "delete" action in the UI.

    A conversation is considered stale when *all* of the following hold:

    1. ``last_message_at`` is older than ``age_days`` (default: 30 days).
    2. It is not yet archived.
    3. It either has no messages, or its most recent message is older than
       the same threshold.
    """
    from agents.models import Conversation

    threshold_days = age_days if age_days is not None else getattr(
        settings, 'AGENTS_STALE_CONVERSATION_DAYS', 30,
    )
    cutoff = timezone.now() - timedelta(days=threshold_days)

    qs = Conversation.objects.filter(
        archived_at__isnull=True,
    ).filter(
        Q(last_message_at__lt=cutoff)
        | (Q(last_message_at__isnull=True) & Q(created_at__lt=cutoff))
    )

    archived_count = qs.update(archived_at=timezone.now())
    return {'archived': archived_count, 'cutoff': cutoff.isoformat()}


@shared_task(bind=True, name='agents.tasks.cleanup_stuck_runs')
def cleanup_stuck_runs(self, *, older_than_minutes: int | None = None):
    """Mark agent runs that never finished as failed.

    A run normally ends as completed, failed, cancelled or no_answer. If the
    server restarts mid-run (a deploy, or Render's free instance sleeping), no
    code gets to record that and the run stays 'running' forever, which skews
    the usage stats. Runs take seconds to a few minutes, so anything still
    'running' after ``older_than_minutes`` (default 15) is treated as lost.
    """
    from agents.models import AgentRun

    minutes = older_than_minutes if older_than_minutes is not None else getattr(
        settings, 'AGENTS_STUCK_RUN_MINUTES', 15,
    )
    cutoff = timezone.now() - timedelta(minutes=minutes)
    fixed = AgentRun.objects.filter(status='running', started_at__lt=cutoff).update(
        status='failed',
        error_message='Interrupted: the run never finished (server restart or lost connection)',
        finished_at=timezone.now(),
    )
    return {'marked_failed': fixed, 'cutoff': cutoff.isoformat()}
