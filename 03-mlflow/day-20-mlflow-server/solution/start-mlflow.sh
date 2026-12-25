#!/usr/bin/env bash
# Start a local MLflow tracking server in the background.
set -euo pipefail

BASE="${MLFLOW_BASE:-/root/code}"
PORT="${MLFLOW_PORT:-5000}"
mkdir -p "$BASE/mlflow-backend" "$BASE/mlflow-artifacts"

# '*' accepts any origin and host. The lab proxy needs it; a real server does not.
nohup mlflow server \
  --host 0.0.0.0 \
  --port "$PORT" \
  --backend-store-uri "sqlite:///$BASE/mlflow-backend/mlflow.db" \
  --default-artifact-root "$BASE/mlflow-artifacts/" \
  --cors-allowed-origins '*' \
  --allowed-hosts '*' \
  > "$BASE/mlflow.log" 2>&1 &
echo "MLflow starting on port $PORT (pid $!), log: $BASE/mlflow.log"
