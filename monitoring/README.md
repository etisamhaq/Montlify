# Monitoring — Prometheus metrics → Grafana Cloud (optional)

> **Optional.** The hosted Montlify site does not run this: production
> monitoring is Sentry plus UptimeRobot. Use this folder if you want Grafana
> dashboards (request rate, errors, latency), for example when self-hosting.
> It needs an always-on machine to run the Alloy agent.

The backend exposes Prometheus metrics at a **token-protected** `/metrics`
endpoint. A **Grafana Alloy** agent scrapes it and `remote_write`s the samples to
**Grafana Cloud** (free tier), where you view them on the included dashboard.

```
Django /metrics ──scrape──▶ Grafana Alloy ──remote_write──▶ Grafana Cloud ◀── browser
  (Render)                   (this folder)                    (free tier)
```

> Grafana Cloud has no cloud-side scraper — an agent (Alloy) must run somewhere
> that's **on** while you want data collected.

## 1. Set the metrics token on the backend

Generate a long random string and set it as `METRICS_TOKEN` in the backend's
environment. Without it, `/metrics` returns 403 in
production (this is intentional — the endpoint must never be public).

Verify after it redeploys:
```bash
curl -H "Authorization: Bearer <token>" https://<your-backend-host>/metrics | head
```

## 2. Create a Grafana Cloud account (free)

1. Sign up at https://grafana.com → create a stack.
2. In the stack: **Prometheus → "Send Metrics"**. Copy:
   - the **remote write endpoint** (ends with `/api/prom/push`),
   - the **username** (a numeric instance id),
   - a generated **API token** (role: *MetricsPublisher*).

## 3. Run Alloy (the collector)

```bash
cd monitoring
cp .env.example .env      # fill METRICS_TOKEN + the 3 Grafana Cloud values
docker compose -f docker-compose.monitoring.yml up -d
docker logs -f montlify-alloy   # should show successful remote_write
```

`.env` is gitignored — keep the token/keys out of the repo.

- **Trying it out:** running Alloy on your own machine is fine.
- **24/7:** run the same compose file on an always-on host (a small VM or an
  always-free cloud box). The config is identical.

> On Render's free tier, a 60 s scrape also keeps the service from sleeping,
> and uses most of the ~750 free instance hours a month. That's fine for one
> service; mind it if you add others.

## 4. Import the dashboard

In Grafana Cloud: **Dashboards → New → Import → Upload JSON file** →
`monitoring/grafana-dashboard.json`. When prompted, pick your Grafana Cloud
**Prometheus** datasource. Panels: request rate, status codes, error rate,
latency p50/p95/p99, top views, and backend up/down.

## Metric reference (django-prometheus)

- `django_http_requests_total_by_method_total{method}` — request counter
- `django_http_responses_total_by_status_total{status}` — response counter
- `django_http_responses_total_by_status_view_method_total{status,view,method}`
- `django_http_requests_latency_seconds_by_view_method_bucket{le,...}` — latency histogram

To also instrument DB/cache query timings later, switch the `ENGINE`/cache
`BACKEND` to the `django_prometheus.*` variants (optional; not enabled to keep
the setup simple).
