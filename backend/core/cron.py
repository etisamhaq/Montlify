"""Scheduled jobs triggered over HTTP (GitHub Actions cron).

There is no Celery beat/worker on the hosted free tier, so an external
scheduler POSTs to ``/api/internal/cron/<group>/`` with the shared secret in
the ``X-Cron-Secret`` header. Jobs run synchronously in the request.
Disabled (404) unless ``CRON_SECRET`` is set.
"""
import hmac
import logging
import time

from django.conf import settings
from django.http import Http404, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

logger = logging.getLogger(__name__)


def _jobs():
    from accounts import tasks as accounts_tasks
    from agents import tasks as agents_tasks
    from tools import tasks as tools_tasks

    return {
        # Every few hours
        'frequent': [
            accounts_tasks.check_usage_limits,
            tools_tasks.monitor_api_keys,
        ],
        # Once a day
        'daily': [
            accounts_tasks.cleanup_old_sessions,
            accounts_tasks.reset_monthly_usage,
            agents_tasks.cleanup_stale_conversations,
        ],
    }


def _authorized(request):
    secret = getattr(settings, 'CRON_SECRET', '')
    if not secret:
        return None  # feature disabled
    given = request.headers.get('X-Cron-Secret', '')
    return hmac.compare_digest(given.encode(), secret.encode())


@csrf_exempt
@require_POST
def run_cron_group(request, group):
    authorized = _authorized(request)
    if authorized is None:
        raise Http404
    if not authorized:
        return JsonResponse({'detail': 'Forbidden'}, status=403)

    jobs = _jobs().get(group)
    if jobs is None:
        raise Http404

    results, ok = {}, True
    for task in jobs:
        start = time.monotonic()
        try:
            value = task.run()
            # Tasks catch their own errors and return False on failure.
            success = value is not False
            results[task.name] = {'ok': success, 'result': _jsonable(value)}
        except Exception as exc:  # keep running the other jobs
            logger.exception('Cron job %s failed', task.name)
            success = False
            results[task.name] = {'ok': False, 'error': str(exc)[:300]}
        results[task.name]['seconds'] = round(time.monotonic() - start, 2)
        ok = ok and success

    logger.info('Cron group %s finished ok=%s results=%s', group, ok, results)
    return JsonResponse({'group': group, 'ok': ok, 'jobs': results}, status=200 if ok else 500)


def _jsonable(value):
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    return str(value)
