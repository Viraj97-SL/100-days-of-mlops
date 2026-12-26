# Day 52: Fix a Broken Jupyter + MLflow + SeaweedFS Compose Stack

**Symptom:** the SeaweedFS page is on the wrong port, and Jupyter asks for a token.
**Root cause:** two port mappings were swapped, and one setting was missing.
**Tools:** Docker Compose

## Fix

```diff
 seaweedfs:
   ports:
-    - "9001:8333"
-    - "9000:8888"
+    - "9000:8333"   # S3 API
+    - "9001:8888"   # Filer UI

 jupyter:
+  command: start-notebook.sh --NotebookApp.token=''
```

Full file: [`solution/docker-compose.yml`](solution/docker-compose.yml)

## Verify

```bash
docker compose up -d
docker compose ps
curl -I http://localhost:8888/    # Jupyter
curl -I http://localhost:5000/    # MLflow
curl -I http://localhost:9001/    # SeaweedFS
```

The [tests](../../tests/test_docker.py) only check that the file is valid. I did not re-run this stack.

## Lesson

Ports read as `your machine:container`. The right-hand number is fixed by the program. The left-hand one is your choice.

Swapped ports are confusing because **both still answer**, just with the wrong service.

## Production notes

*Added afterwards; not part of the lab.*

- **A Jupyter server with no token lets anyone who can reach it run code on it.** Publish it only to your own machine: `"127.0.0.1:8888:8888"`. The same is sensible for the other ports.
- The Jupyter project now publishes its images on `quay.io`. The `jupyter/...` images on Docker Hub are no longer updated.
- `docker compose down -v` deletes the volumes, including your MLflow history. Leave out `-v` to keep them.
