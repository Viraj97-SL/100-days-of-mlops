# Day 50: Create Docker Image for ML Training Environment

**Goal:** train with the same setup on every machine.
**Tools:** Docker

## Fix

```dockerfile
FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir scikit-learn pandas numpy joblib
COPY train.py .
CMD ["python3", "train.py"]
```

Files: [`Dockerfile`](solution/Dockerfile) and a small stand-in [`train.py`](solution/train.py)

## Verify

```bash
docker build -t ml-trainer:v1 .
docker run --rm ml-trainer:v1
```

The [tests](../../tests/test_docker.py) build and run it.

## Lesson

Order matters. Docker reuses every step before the first change. With the libraries installed **before** the code is copied, editing `train.py` rebuilds in seconds.

## Production notes

*Added afterwards; not part of the lab.*

- **This image is not reproducible yet.** No versions are pinned, so a build next month may install different libraries. Use a lockfile ([Day 3](../../01-foundations/day-03-uv-lockfile/)).
- `model.pkl` is saved inside the container, and `--rm` deletes it. Mount a folder, or upload it to a registry such as MLflow.
- Add a `.dockerignore` file to keep data, `.git` and passwords out of the build.
- The container runs as root by default. Add a normal user with `USER`.
