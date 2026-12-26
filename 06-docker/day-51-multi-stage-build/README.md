# Day 51: Create Multi-Stage Docker Build for ML Serving

**Symptom:** the serving image contains the training code and tools.
**Root cause:** one build stage did everything.
**Tools:** Docker, Flask

## Fix

```dockerfile
FROM python:3.11-slim AS builder
...
RUN python3 train_model.py

FROM python:3.11-slim
...
COPY --from=builder /app/model.pkl .
```

Only what you copy from `builder` reaches the final image. Full files: [`solution/`](solution/)

## What went wrong on the way

The image worked, but the lab's check failed:

```text
Bind for 0.0.0.0:8090 failed: port is already allocated
```

My own test container was still running in the background and holding the port:

```bash
docker ps
docker stop <container-id>
```

## Verify

The [tests](../../tests/test_docker.py) check that the final image has no training script and cannot import pandas.

## Lesson

A multi-stage build works like a workshop and a shop. You need the tools to make the product, but you do not ship them.

## Production notes

*Added afterwards; not part of the lab.*

- **Both stages must use the same library versions.** The lab installed scikit-learn separately in each, with no versions, so they could drift apart. A model saved by one version may fail or behave differently in another. The solution shares one `requirements-model.txt`.
- Training inside `docker build` suits a demo. For real models, train separately and copy in an approved version from a registry.
- Replace Flask's development server with Gunicorn, as on [Day 66](../../07-serving/day-66-production-stack/).
