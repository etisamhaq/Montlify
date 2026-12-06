# Load the Celery app when Django starts so @shared_task binds to it and
# picks up the CELERY_* settings (broker, CELERY_TASK_ALWAYS_EAGER, ...).
from .celery import app as celery_app

__all__ = ('celery_app',)
