# Day 66: Production Model Serving with Docker Compose

**Symptom:** `nginx /predict did not return JSON`
**Root cause:** nginx and Prometheus both used port 8000, but the API listens on 5000.
**Tools:** Flask, Redis, nginx, Prometheus, Grafana

```mermaid
flowchart LR
  C["client"] --> N["nginx"] --> A["model API"] --> R["Redis: rate limit"]
  P["Prometheus"] -->|"/metrics"| A
  G["Grafana"] --> P
```

## Fix

```diff
-server model-api:8000;
+server model-api:5000;
```

The same change is needed in `prometheus.yml`. The API also needs a metrics page:

```python
PrometheusMetrics(app)
```

Then I built a Grafana dashboard showing the request rate. My notes end before the last successful check, so the files here are my own rebuild: [`solution/`](solution/).

```bash
GRAFANA_PASSWORD=choose-one docker compose up -d --build
```

## Verify

The [tests](../../tests/test_docker.py) start the whole stack and check that:

- a prediction works through nginx
- Prometheus collects the API's metrics
- Grafana loads the dashboard

## Lesson

When nginx cannot reach the app, it answers with its own HTML error page. "Not JSON" therefore pointed at the connection, not the model.

Follow the request one step at a time: the app itself, then nginx, then Prometheus.

## Production notes

*Added afterwards; not part of the lab.*

I changed four things from the lab version:

- **The API is not published directly.** The rate limit trusts the `X-Real-IP` header set by nginx. Anyone who can reach the API directly could send a fake one and avoid the limit.
- **The rate limit cannot get stuck.** Counting and setting the expiry are now one step. As two steps, a crash in between would block that client for good.
- **`/metrics` is hidden from the public**, and Gunicorn replaces the development server.
- **The dashboard is a file**, so it is still there after Grafana is rebuilt.

Still to do before real use: HTTPS, fixed image versions instead of `latest`, and a decision on what happens when Redis is down. At the moment, every prediction would fail.
