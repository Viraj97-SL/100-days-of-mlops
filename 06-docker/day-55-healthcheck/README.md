# Day 55: Fix a Broken Dockerfile HEALTHCHECK and EXPOSE

**Symptom:** the app works, but Docker reports it as `unhealthy`.
**Root cause:** the health check called the wrong address, and `EXPOSE` was missing.
**Tools:** Docker, Flask

## Fix

```dockerfile
EXPOSE 8085
HEALTHCHECK --interval=5s --timeout=3s --start-period=10s --retries=3 \
  CMD ["python3", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8085/health', timeout=2)"]
```

Full files: [`solution/`](solution/). My notes do not record the original address.

In the lab I tried `curl` first, with Python as a backup. `python:3.11-slim` has no `curl`, so only the backup ever ran. This version uses Python alone.

## Verify

```bash
docker inspect --format '{{.State.Health.Status}}' ml-health-api
```

The [tests](../../tests/test_docker.py) wait for `healthy`, move the app to another port, and wait for `unhealthy`.

## Lesson

The check runs **inside** the container, so it needs the container's port and only the tools in that image.

`EXPOSE` is a label. It does not open anything; `-p` does.

## Production notes

*Added afterwards; not part of the lab.*

- Plain Docker only **reports** `unhealthy`. It does not restart the container.
- Kubernetes ignores `HEALTHCHECK`. Define liveness and readiness probes there.
- Keep the check light. If it also tests the database, a slow database can make every copy of the app look broken.
