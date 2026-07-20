"""Lightweight health/keep-alive endpoint.

Intentionally does NOT touch the database, cache, or any external service so
it stays fast and cheap. Its main jobs are:

- Keep-alive pings (e.g. from an uptime monitor) to stop the Render free-tier
  web service from spinning down after ~15 min of inactivity.
- A trivial liveness probe that returns 200 as long as the process is up.

For a deeper readiness check (DB, cache, etc.) add a separate endpoint — this
one is deliberately dependency-free.
"""

from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe


@never_cache
@require_safe  # GET and HEAD only
def healthz(request):
    return JsonResponse({'status': 'ok', 'service': 'montlify-backend'})
