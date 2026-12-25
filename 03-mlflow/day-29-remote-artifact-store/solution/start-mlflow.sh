#!/usr/bin/env bash
# MLflow with PostgreSQL for metadata and S3-compatible storage for artifacts.
# Set these first: DATABASE_URL, AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY.
set -euo pipefail

: "${DATABASE_URL:?set DATABASE_URL}"
: "${AWS_ACCESS_KEY_ID:?set AWS_ACCESS_KEY_ID}"
: "${AWS_SECRET_ACCESS_KEY:?set AWS_SECRET_ACCESS_KEY}"
export MLFLOW_S3_ENDPOINT_URL="${MLFLOW_S3_ENDPOINT_URL:-http://localhost:8333}"

nohup mlflow server \
  --host 0.0.0.0 \
  --port "${MLFLOW_PORT:-5000}" \
  --backend-store-uri "$DATABASE_URL" \
  --default-artifact-root s3://mlflow-artifacts/ \
  --cors-allowed-origins '*' \
  --allowed-hosts '*' \
  > "${MLFLOW_LOG:-/tmp/mlflow.log}" 2>&1 &
