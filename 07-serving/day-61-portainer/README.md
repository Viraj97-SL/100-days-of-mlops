# Day 61: Deploy a Model-Serving Container via Portainer

**Goal:** start a model container from a web page.
**Tools:** Portainer, Docker

## Fix

| Field | Value |
|---|---|
| Name | `fraud-api` |
| Image | `fraud-detector:v1` |
| Port | `8085` to `8085` |
| Bind mount | `/root/code/serving` to `/app` |

[`solution/docker-compose.yml`](solution/docker-compose.yml) describes the same container as code.

## What went wrong on the way

- **Image name.** The form puts `docker.io/` in front. The image existed only on that machine, so I removed it.
- **Volume type.** The form starts on **Volume**. I had to switch to **Bind** before I could enter a folder path.

## Verify

```bash
docker inspect fraud-api --format '{{range .Mounts}}{{.Source}} -> {{.Destination}}{{end}}'
curl http://localhost:8085/health
```

I did not re-run this lab. The [tests](../../tests/test_docker.py) only check that the Compose file is valid.

## Lesson

| Type | Where the files are |
|---|---|
| Bind mount | A folder you choose on the machine |
| Volume | Storage managed by Docker |

## Production notes

*Added afterwards; not part of the lab.*

- **A bind mount hides what is in the image.** The container runs whatever is in the folder, so `fraud-detector:v1` no longer tells you which code or model is live.
- Portainer controls Docker through `docker.sock`, which amounts to administrator access to the machine. Protect it with a strong login, and do not expose it to the internet.
- A form leaves no history. Keep the settings in Git and use the page for looking around.
