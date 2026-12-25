# Day 29: Fix MLflow's Remote Artifact-Store Wiring (PostgreSQL + SeaweedFS)

**Symptom:** runs appear in MLflow, but their model files never arrive.
**Root cause:** first the server, then my own terminal, had no access to the storage.
**Tools:** MLflow, PostgreSQL, SeaweedFS

## Root cause

MLflow stores records and files in different places. By default the **client** uploads files itself:

```mermaid
flowchart LR
  C["Training script"] -->|"parameters, metrics"| M["MLflow server"] --> P["PostgreSQL"]
  C -->|"model files, directly"| S["SeaweedFS"]
```

## Fix

**On the server**, set the bucket and the storage details in [`start-mlflow.sh`](solution/start-mlflow.sh):

```bash
export AWS_ACCESS_KEY_ID=... AWS_SECRET_ACCESS_KEY=...
export MLFLOW_S3_ENDPOINT_URL=http://localhost:8333
mlflow server ... --default-artifact-root s3://mlflow-artifacts/
```

**In the terminal running the script**, set the same three variables.

## What went wrong on the way

I fixed only the server at first, and the script still failed:

```text
botocore.exceptions.NoCredentialsError: Unable to locate credentials
```

## Verify

I rebuilt this with real PostgreSQL and SeaweedFS servers:

| Setup | Client has storage keys? | Result |
|---|---|---|
| Direct upload, as in the lab | No | `NoCredentialsError` |
| Direct upload, as in the lab | Yes | Works |
| Upload through the server | **No** | **Works** |

## Lesson

Check which program makes the failing call. The traceback came from my script, not the server, so changing the server could not fix it.

## Production notes

*Added afterwards; not part of the lab.*

- **Let the server handle uploads.** Replace `--default-artifact-root s3://...` with `--artifacts-destination s3://mlflow-artifacts/`. Only the server then needs storage keys.
- Existing experiments keep their old storage location. Create a new experiment after changing it.
- Name the database driver, for example `postgresql+psycopg2://`. With a recent SQLAlchemy, plain `postgresql://` looked for a different driver, and my server failed to start.
- If the endpoint variable is missing, the client contacts Amazon's servers instead of yours.
