# Day 54: Push ML Model Images to Container Registry

**Symptom:** the image exists on one machine, and nobody else can use it.
**Root cause:** the script built the image, but never published it.
**Tools:** Docker, registry:2

## Fix

```bash
docker tag  fraud-detector:v1 localhost:5555/fraud-detector:v1
docker push localhost:5555/fraud-detector:v1
```

Full script: [`solution/push.sh`](solution/push.sh)

## Verify

```bash
curl http://localhost:5555/v2/_catalog
curl http://localhost:5555/v2/fraud-detector/tags/list
```

The [tests](../../tests/test_docker.py) push to a real local registry and read the tag back.

## Lesson

The registry's address is **part of the image name**. `docker tag` only adds that name on your machine. Nothing is uploaded until `docker push`.

## Production notes

*Added afterwards; not part of the lab.*

- **A tag can be moved.** Someone can push a different image as `v1`. For a fixed version, deploy by digest: `image@sha256:...`.
- This registry has no login and no encryption. That is fine on `localhost` and nowhere else.
- Scan images for known problems before publishing, for example with Trivy.
