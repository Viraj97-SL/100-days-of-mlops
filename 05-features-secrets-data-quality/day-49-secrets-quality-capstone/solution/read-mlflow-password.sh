#!/usr/bin/env bash
# Print the MLflow password from Vault, or fail with a clear reason.
# Needs VAULT_ADDR and VAULT_TOKEN.
set -euo pipefail

BODY=$(mktemp)
trap 'rm -f "$BODY"' EXIT

STATUS=$(curl -sS -o "$BODY" -w '%{http_code}' \
  -H "X-Vault-Token: $VAULT_TOKEN" \
  "$VAULT_ADDR/v1/secret/data/mlflow")

if [ "$STATUS" != "200" ]; then
  echo "::error::Vault returned HTTP $STATUS for secret/data/mlflow" >&2
  exit 1
fi

# KV v2 wraps the secret, which is why "data" appears twice.
PASSWORD=$(jq -r '.data.data.mlflow_password // empty' "$BODY")
if [ -z "$PASSWORD" ]; then
  echo "::error::mlflow_password is missing or empty" >&2
  exit 1
fi
printf '%s' "$PASSWORD"
