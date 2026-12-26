import os
from celery import Celery
from celery.schedules import crontab
from django.conf import settings

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')

app = Celery('core')

app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()


# Sentry is initialised from Django settings (core/settings.py), which the
# worker loads too, so no separate celeryd_init hook is needed.

# Celery Beat Schedule
app.conf.beat_schedule = {
    # Check and reset monthly usage daily at midnight
    'reset-monthly-usage': {
        'task': 'accounts.tasks.reset_monthly_usage',
        'schedule': crontab(minute=0, hour=0),  # Daily at midnight
    },

    # Check usage limits every hour
    'check-usage-limits': {
        'task': 'accounts.tasks.check_usage_limits',
        'schedule': crontab(minute=0),  # Every hour
    },

    # Clean up old data daily at 2 AM
    'cleanup-old-sessions': {
        'task': 'accounts.tasks.cleanup_old_sessions',
        'schedule': crontab(minute=0, hour=2),
    },

    # ── Agents ──────────────────────────────────────────────────────────
    # Trim abandoned / stale chat conversations daily at 3 AM.
    'agents-cleanup-stale-conversations': {
        'task': 'agents.tasks.cleanup_stale_conversations',
        'schedule': crontab(minute=0, hour=3),
    },
    # Resume runs interrupted by a restart; fail the ones that can't be.
    'agents-cleanup-stuck-runs': {
        'task': 'agents.tasks.cleanup_stuck_runs',
        'schedule': crontab(minute='*/30'),
    },
    # Expire approval requests nobody answered (they count as declined).
    'agents-expire-pending-approvals': {
        'task': 'agents.tasks.expire_pending_approvals',
        'schedule': crontab(minute='*/30'),
    },
    # Scheduled routines (#27). The hosted cron calls the same task hourly.
    'agents-run-due-routines': {
        'task': 'agents.tasks.run_due_routines',
        'schedule': crontab(minute='*/10'),
    },

    # ── Tools maintenance ─────────────────────────────────────────────────
    # Monitor Groq API keys (rate limit / circuit breaker state) every 5 minutes.
    'monitor-api-keys': {
        'task': 'tools.monitor_api_keys',
        'schedule': crontab(minute='*/5'),
    },

    # Sweep stale AI cache entries hourly.
    'cleanup-old-cache': {
        'task': 'tools.cleanup_old_cache',
        'schedule': crontab(minute=15),
    },
}

@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')