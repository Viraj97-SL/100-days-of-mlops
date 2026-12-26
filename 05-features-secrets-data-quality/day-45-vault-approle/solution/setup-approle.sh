#!/usr/bin/env bash
# Let MLflow log in to Vault as a machine and read only its own secret.
# Needs VAULT_ADDR and an administrator's VAULT_TOKEN.
set -euo pipefail
cd "$(dirname "$0")"

vault policy write mlflow-reader mlflow-reader.hcl
vault auth list | grep -q '^approle/' || vault auth enable approle
vault write auth/approle/role/mlflow \
  token_policies="mlflow-reader" \
  token_ttl=1h \
  token_max_ttl=4h
