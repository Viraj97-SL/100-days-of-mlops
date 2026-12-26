# Day 49: Secrets + Data-Quality Integration Capstone

**Goal:** release a model through three connected CI jobs.
**Tools:** Vault, Gitea Actions, Great Expectations, MLflow

```mermaid
flowchart LR
  A["fetch-secret"] --> B["data-quality"] --> C["register-model"] --> D["merge"] --> E["production alias"]
```

## Fix

1. Store the password in Vault **before** opening the pull request, or the first job fails.
2. Write the step that reads it. The key part is the path inside the reply:

```bash
jq -r '.data.data.mlflow_password // empty'
```

3. Open the pull request, wait for three green jobs, and merge.
4. Give the new model version the `production` alias.

The version in [`solution/read-mlflow-password.sh`](solution/read-mlflow-password.sh) also reports the HTTP status, so "no permission" and "no such secret" look different.

## What went wrong on the way

My first submission failed on the very last step:

> Alias `production` not set on `fraud-detector`

Every job was green, but I had not set the alias.

## Verify

The [tests](../../tests/test_docker.py) run the script against a real Vault server: with no secret, with the right token, and with a token that has no access.

## Lesson

A green pipeline shows that the pipeline worked, not that the release is finished. Any manual step left over needs a checklist, or its own job.

## Production notes

*Added afterwards; not part of the lab.*

- **Fetching a secret in one job does not give it to the next.** Each job starts fresh. In this workflow the first job proved that the password exists, but I saw nothing that passed it on. Read it in the job that needs it.
- The lab read a long-lived token from a file on the runner. Use a short-lived login ([Day 45](../day-45-vault-approle/)).
- Never print a secret. The lab printed its length, and even that is best avoided.
