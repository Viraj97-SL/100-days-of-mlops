# Day 45: Authenticate MLflow to Vault via AppRole and Fix Its KV Policy

**Symptom:** MLflow cannot start, because it cannot read its password.
**Root cause:** wrong policy path, no machine login, then a typo in a policy name.
**Tools:** HashiCorp Vault

## Fix

1. **Policy.** Secrets are read from `secret/data/...`, although the command line shows `secret/...`:

```hcl
path "secret/data/mlflow" {
  capabilities = ["read"]
}
```

2. **Machine login**, and a role that uses the policy:

```bash
vault auth enable approle
vault write auth/approle/role/mlflow token_policies="mlflow-reader"
```

Full files: [`mlflow-reader.hcl`](solution/mlflow-reader.hcl), [`setup-approle.sh`](solution/setup-approle.sh)

## What went wrong on the way

> AppRole role `mlflow` exists but is not bound to the `mlflow-reader` policy (token_policies=['mlflow_reader']).

I had typed an underscore instead of a hyphen.

## Verify

The [tests](../../tests/test_docker.py) use a real Vault server:

| Token from | `secret/mlflow` | `secret/other` |
|---|---|---|
| Correct policy | Can read | HTTP 403 |
| `mlflow_reader` (typo) | HTTP 403 | Not tested |

## Lesson

**Vault accepts a policy name that does not exist.** The login still works, and only the read fails. If a login succeeds but access is denied, check the token's policies first.

## Production notes

*Added afterwards; not part of the lab.*

- Give tokens a short life. The script uses one hour.
- The `secret_id` is a password. Limit how often and how long it works, and deliver it separately from the `role_id`.
- On Kubernetes or a cloud provider, use the platform's own identity instead. Then there is no first password to protect.
- Dev mode keeps everything in memory and has a known root token. Never use it for real secrets.
