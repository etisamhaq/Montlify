# Monitoring — Prometheus metrics → Grafana Cloud

Montlify's backend exposes Prometheus metrics at a **token-protected** `/metrics`
endpoint. A **Grafana Alloy** agent scrapes it and `remote_write`s the samples to
**Grafana Cloud** (free tier), where you view them on the included dashboard.

```
Django /metrics ──scrape──▶ Grafana Alloy ──remote_write──▶ Grafana Cloud ◀── browser
  (Render)                   (this folder)                    (free tier)
```

> Grafana Cloud has no cloud-side scraper — an agent (Alloy) must run somewhere
> that's **on** while you want data collected.

## 1. Set the metrics token on the backend (Render)

Generate a long random string and set it as `METRICS_TOKEN` on the Render
backend service (Environment tab). Without it, `/metrics` returns 403 in
production (this is intentional — the endpoint must never be public).

Verify after it redeploys:
```bash
curl -H "Authorization: Bearer <token>" https://montlify-backend-tnsi.onrender.com/metrics | head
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

- **Now (build the dashboard):** running Alloy on your machine is fine.
- **24/7 later:** run the same compose file on an always-on host (a small VM /
  always-free cloud box). The config is identical.

> Note: keep-alive is currently handled by UptimeRobot pinging `/healthz/`
> every 5 min. A 60s scrape would also keep the free Render service warm — but it consumes most of the ~750 free instance
> hours/month. That's OK for a single service; mind it if you add others.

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
