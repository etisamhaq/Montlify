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
    """Resume agent runs that were interrupted, and fail the ones that can't be.

    A run normally ends as completed, failed, cancelled or no_answer. If the
    server restarts mid-run (a deploy, or Render's free instance sleeping), no
    code gets to record that and the run stays 'running'. Every finished step
    is saved, so such a run can usually be continued from where it stopped.

    A 'running' run whose last saved step (heartbeat) is older than
    ``older_than_minutes`` (default ``AGENTS_STUCK_RUN_MINUTES``, 15) was
    interrupted. Up to ``AGENTS_RESUME_BATCH`` of them are resumed per call;
    the answer lands in the conversation for the user to see later. A run is
    resumed at most ``AGENTS_MAX_RESUMES`` times, and not at all once it is
    older than ``AGENTS_RESUME_MAX_AGE_HOURS``; those are marked failed.
    """
    import logging

    from django.db.models import F

    from agents.models import AgentRun
    from agents.services.runner import AgentRunner

    logger = logging.getLogger(__name__)
    minutes = older_than_minutes if older_than_minutes is not None else getattr(
        settings, 'AGENTS_STUCK_RUN_MINUTES', 15,
    )
    max_resumes = int(getattr(settings, 'AGENTS_MAX_RESUMES', 1))
    batch = int(getattr(settings, 'AGENTS_RESUME_BATCH', 2))
    max_age = timedelta(hours=float(getattr(settings, 'AGENTS_RESUME_MAX_AGE_HOURS', 12)))

    now = timezone.now()
    cutoff = now - timedelta(minutes=minutes)
    stale = AgentRun.objects.filter(status='running').filter(
        Q(heartbeat_at__lt=cutoff) | Q(heartbeat_at__isnull=True, started_at__lt=cutoff)
    )

    resumed = []
    candidates = stale.filter(resume_count__lt=max_resumes, started_at__gte=now - max_age)
    for run in candidates.order_by('started_at')[:max(0, batch)]:
        # Claim the run so a second cron call can't resume it at the same time.
        claimed = AgentRun.objects.filter(
            id=run.id, status='running', resume_count=run.resume_count,
        ).update(resume_count=F('resume_count') + 1, heartbeat_at=timezone.now())
        if not claimed:
            continue
        run.refresh_from_db()
        try:
            final = {}
            for event in AgentRunner().resume(run, stream=False):
                if event['type'] == 'done':
                    final = event['data']
            resumed.append({'run_id': str(run.id), 'status': final.get('status')})
        except Exception:  # noqa: BLE001 — one bad run must not stop the job
            logger.exception('Resuming agent run %s failed', run.id)

    # What is still stale now could not be resumed (too old, resumed too often,
    # or beyond this call's batch and too old to wait for the next one).
    still_stale = AgentRun.objects.filter(status='running').filter(
        Q(heartbeat_at__lt=cutoff) | Q(heartbeat_at__isnull=True, started_at__lt=cutoff)
    ).filter(Q(resume_count__gte=max_resumes) | Q(started_at__lt=now - max_age))
    fixed = still_stale.update(
        status='failed',
        error_message='Interrupted: the run never finished (server restart or lost connection)',
        finished_at=timezone.now(),
    )
    return {'resumed': resumed, 'marked_failed': fixed, 'cutoff': cutoff.isoformat()}


@shared_task(bind=True, name='agents.tasks.expire_pending_approvals')
def expire_pending_approvals(self):
    """Expire approval requests nobody answered (default deny).

    An action waiting longer than ``AGENTS_APPROVAL_TTL_MINUTES`` is marked
    expired and never runs; its run is closed as cancelled.
    """
    from agents.services.approvals import expire_overdue

    return expire_overdue()


@shared_task(bind=True, name='agents.tasks.run_due_routines')
def run_due_routines(self):
    """Run scheduled routines whose time has come and email the results (#27).

    Called every hour by the ``routines`` cron group. Runs as many due
    routines as fit in ``AGENTS_ROUTINES_TIME_BUDGET_S``; the rest wait for
    the next call.
    """
    from agents.personal.routines import run_due

    return run_due()
