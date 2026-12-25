# Day 20: Start the MLflow Tracking Server

**Goal:** run a tracking server that the whole team can reach.
**Tools:** MLflow, SQLite

## Fix

```bash
mkdir -p /root/code/mlflow-backend /root/code/mlflow-artifacts

nohup mlflow server \
  --host 0.0.0.0 --port 5000 \
  --backend-store-uri sqlite:////root/code/mlflow-backend/mlflow.db \
  --default-artifact-root /root/code/mlflow-artifacts/ \
  --cors-allowed-origins '*' --allowed-hosts '*' \
  > /root/code/mlflow.log 2>&1 &
```

Full script: [`solution/start-mlflow.sh`](solution/start-mlflow.sh)

| Part | Stores |
|---|---|
| Backend store | Small records: parameters, metrics, tags |
| Artifact root | Large files: models, plots |

## Verify

```bash
curl http://localhost:5000/health
ls /root/code/mlflow-backend/      # mlflow.db
```

I re-ran the script outside the lab. The server answered and created its database.

## Lesson

- An absolute SQLite path needs **four** slashes: `sqlite:///` plus `/root/...`.
- Create the database folder first, because the server will not do it for you.
- `nohup ... &` keeps the server running after the terminal closes.

## Production notes

*Added afterwards; not part of the lab.*

- **There is no login here.** With `--host 0.0.0.0` and `'*'`, anyone who can reach the port can read and change everything. List real hostnames and put authentication in front.
- Use PostgreSQL when several people write at once ([Day 29](../day-29-remote-artifact-store/)).
- Run it under systemd, Docker or Kubernetes. `nohup` does not restart it after a crash or reboot.
