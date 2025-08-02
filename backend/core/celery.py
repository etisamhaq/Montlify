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
    # Reset monthly usage on the 1st of each month at midnight
    'reset-monthly-usage': {
        'task': 'accounts.tasks.reset_monthly_usage',
        'schedule': crontab(minute=0, hour=0, day_of_month=1),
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
}

@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')