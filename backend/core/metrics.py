"""Token-protected Prometheus metrics endpoint.

`/metrics` exposes internal signals (routes, latencies, volumes), so it must not
be public. A Grafana Alloy agent scrapes it with a bearer token that matches
``settings.METRICS_TOKEN``. Auth rules:

- If ``METRICS_TOKEN`` is set: the request must present it as
  ``Authorization: Bearer <token>`` (or ``?token=`` for quick manual checks).
- If it's not set: allowed only when ``DEBUG`` is on (local dev); denied in
  production so metrics can never be exposed by accident.
"""

from django.conf import settings
from django.http import HttpResponseForbidden
from django.views.decorators.cache import never_cache
from django_prometheus.exports import ExportToDjangoView


@never_cache
def protected_metrics(request):
    token = getattr(settings, 'METRICS_TOKEN', '') or ''

    if not token:
        if settings.DEBUG:
            return ExportToDjangoView(request)
        return HttpResponseForbidden('Metrics endpoint is not configured.')

    auth = request.META.get('HTTP_AUTHORIZATION', '')
    provided = auth[7:].strip() if auth.startswith('Bearer ') else request.GET.get('token', '')
    if provided != token:
        return HttpResponseForbidden('Forbidden')

    return ExportToDjangoView(request)
