import os
from celery import Celery
from celery.schedules import crontab
from django.conf import settings

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')

app = Celery('core')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django apps.
app.autodiscover_tasks()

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

    # Dispatch due scheduled agent triggers every minute
    'scan-scheduled-agent-triggers': {
        'task': 'agents.tasks.scan_scheduled_agent_triggers',
        'schedule': crontab(minute='*'),
    },

    # Check connector OAuth/token health every 15 minutes
    'check-agent-connector-health': {
        'task': 'agents.tasks.check_agent_connector_health',
        'schedule': crontab(minute='*/15'),
    },

    # Evaluate reliability alert signals every 5 minutes
    'evaluate-agent-reliability-alerts': {
        'task': 'agents.tasks.evaluate_agent_reliability_alerts',
        'schedule': crontab(minute='*/5'),
    },
}

@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')