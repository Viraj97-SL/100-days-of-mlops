# Day 29: Fix MLflow's Remote Artifact-Store Wiring (PostgreSQL + SeaweedFS)

**Time:** 50 minutes · **Tools:** MLflow, PostgreSQL, SeaweedFS

## What you will learn

- Why a team moves from SQLite and a folder to PostgreSQL and object storage
- What S3, a bucket, an endpoint and access keys are
- Which program uploads the model file, the client or the server
- How to tell from an error message which program failed

## The problem

Your MLflow server has moved from a laptop to a shared machine. Records now go to a PostgreSQL database, and model files should go to a storage system called SeaweedFS.

A colleague runs a test script. The run appears in the browser with its metrics. Everything looks fine, until someone tries to download the model. **The storage is empty.** Half of the system works, and that is exactly the half people look at.

You are done when one test run leaves its records in the database **and** its model file in the storage.

## Theory

### Why change what worked on Day 20?

| | SQLite and a folder | PostgreSQL and object storage |
|---|---|---|
| Where | One computer | Reachable over the network |
| Many people writing at once | They have to wait for each other | Built for it |
| Space for models | One disk | Can grow |
| Setup | None | Two more servers to run |

**PostgreSQL** is a free database server. Unlike SQLite, it is a program that runs all the time and serves many clients at once.

### Object storage and S3

**Object storage** keeps whole files, called objects, each under a name. You put a file, get a file, or list files. You cannot edit the middle of one. This simplicity lets it grow very large.

**S3** is Amazon's object storage. So many programs learned to speak to it that its language became a standard. Other products speak the same language and are called **S3-compatible**. **SeaweedFS** is one you can run yourself for free.

Four terms:

| Term | Meaning | Here |
|---|---|---|
| **Bucket** | A named container for objects | `mlflow-artifacts` |
| **Endpoint** | The address of the storage server | `http://localhost:8333` |
| **Access key ID** | A user name for programs | `AWS_ACCESS_KEY_ID` |
| **Secret access key** | The password that goes with it | `AWS_SECRET_ACCESS_KEY` |

The variable names contain "AWS" even when Amazon is not involved. MLflow uses Amazon's Python library, `boto3`, and that library reads these names.

### Who carries the file?

This is the key idea of the lesson. A script logs a metric and a model. Do both travel the same way? With `--default-artifact-root s3://...` they do **not**:

```mermaid
flowchart LR
  C["Training script (client)"] -->|"parameters, metrics"| M["MLflow server"] --> P[("PostgreSQL")]
  C -->|"model files, directly"| S["SeaweedFS"]
```

The server only says: "store your files at `s3://mlflow-artifacts/1`". The script then goes there **itself**. So the script needs the endpoint and the keys, exactly as the server does.

There is another way, called **proxied** access:

```mermaid
flowchart LR
  C["Training script (client)"] -->|"records and files"| M["MLflow server"] --> P[("PostgreSQL")]
  M -->|"model files"| S["SeaweedFS"]
```

A **proxy** is a go-between. Compare it with a hotel safe. In the direct way, every guest gets a key to the safe. In the proxied way, guests hand things to the reception desk, and only the desk has the key.

| | Direct | Proxied |
|---|---|---|
| Server flag | `--default-artifact-root s3://...` | `--artifacts-destination s3://...` |
| Address the client is given | `s3://mlflow-artifacts/1` | `mlflow-artifacts:/1` |
| Who needs storage keys | Server **and every client** | Server only |
| Work for the MLflow server | Little | It carries every file |

### Environment variables belong to one process

`export` sets a variable in the current terminal. Programs started from that terminal get a **copy**. Programs started elsewhere do not. If you put `export` in the server's start script, the server has the keys, and your own terminal knows nothing about them. This was my mistake.

## Step by step

You need SeaweedFS, one program named `weed`. Download it for your system from the [SeaweedFS releases page](https://github.com/seaweedfs/seaweedfs/releases) and put it in `~/mlflow-lab`. You also need two Python packages:

```bash
cd ~/mlflow-lab
source env/bin/activate
pip install boto3 psycopg2-binary
```

### 1. Start the storage

First create a user. The key and the secret are practice values that I made up:

```bash
cat > s3.json <<'JSON'
{
  "identities": [
    {
      "name": "mlflow",
      "credentials": [{"accessKey": "practice-key", "secretKey": "practice-secret"}],
      "actions": ["Admin", "Read", "Write", "List", "Tagging"]
    }
  ]
}
JSON
mkdir -p storage
nohup ./weed server -dir=storage -ip=127.0.0.1 -s3 -s3.config=s3.json > weed.log 2>&1 &
echo $! > weed.pid
```

`-s3` switches on the S3-compatible door, on port 8333. Wait about ten seconds, then create the bucket:

```bash
echo "s3.bucket.create -name mlflow-artifacts" | ./weed shell -master=127.0.0.1:9333 -filer=127.0.0.1:8888
```

```text
created bucket mlflow-artifacts
```

### 2. Choose a database

**With Docker**, start a real PostgreSQL:

```bash
docker run --name mlflow-db -d -p 127.0.0.1:5432:5432 \
  -e POSTGRES_USER=mlflow -e POSTGRES_PASSWORD=practice-only -e POSTGRES_DB=mlflow \
  postgres:16
export DATABASE_URL=postgresql+psycopg2://mlflow:practice-only@localhost:5432/mlflow
```

A database address has these parts: `kind+driver://user:password@host:port/database`. The **driver** is the Python package that speaks to the database.

**Without Docker**, use SQLite. Today's fault is in the storage half, so you will see exactly the same behaviour:

```bash
export DATABASE_URL="sqlite:///$PWD/day29.db"
```

### 3. Start the server, direct version

[`solution/start-mlflow.sh`](solution/start-mlflow.sh) checks its settings before it does anything:

```bash
: "${DATABASE_URL:?set DATABASE_URL}"
export MLFLOW_S3_ENDPOINT_URL="${MLFLOW_S3_ENDPOINT_URL:-http://localhost:8333}"
```

- `${NAME:?message}` stops the script with that message if the variable is missing. A clear stop now is better than a strange error later.
- `${NAME:-value}` uses a default if the variable is missing.

The important flags are `--backend-store-uri "$DATABASE_URL"` and `--default-artifact-root s3://mlflow-artifacts/`.

Give the keys **only to this one command**, by writing them in front of it:

```bash
AWS_ACCESS_KEY_ID=practice-key AWS_SECRET_ACCESS_KEY=practice-secret \
MLFLOW_PORT=5002 MLFLOW_LOG="$PWD/day29.log" \
  bash "$REPO/03-mlflow/day-29-remote-artifact-store/solution/start-mlflow.sh"
```

Port 5002 avoids your Day 20 server. This script listens on all network addresses, so do not run it on public Wi-Fi. Wait until `curl http://localhost:5002/health` answers `OK`.

### 4. Reproduce the fault

Save this as `smoke.py`. A **smoke test** is a quick check that the main path works at all.

```python
import mlflow
import mlflow.sklearn
import numpy as np
from sklearn.dummy import DummyClassifier

mlflow.set_experiment("test-remote")
model = DummyClassifier().fit(np.array([[0.0], [1.0]]), [0, 1])
with mlflow.start_run(run_name="smoke-test"):
    mlflow.log_metric("f1_score", 0.8)
    mlflow.sklearn.log_model(model, name="model")
print("round trip finished")
```

```bash
export MLFLOW_TRACKING_URI=http://localhost:5002
python smoke.py
```

```text
botocore.exceptions.NoCredentialsError: Unable to locate credentials
```

Open `http://localhost:5002`. The run is there, with its metric. The model is not.

### 5. Find out who failed

Before you change anything, ask **which program** raised the error. Three clues:

1. The traceback appeared in **your** terminal, so your script failed. The server's errors would be in `day29.log`.
2. The file names in it include `s3_artifact_repo.py` and `botocore`. The script was talking to S3.
3. The server has the keys. You gave them to it.

The conclusion: the client needs the keys too.

### 6. Fix the client

```bash
AWS_ACCESS_KEY_ID=practice-key AWS_SECRET_ACCESS_KEY=practice-secret \
MLFLOW_S3_ENDPOINT_URL=http://localhost:8333 \
  python smoke.py
```

```text
round trip finished
```

Do not trust the message alone. Look into the storage:

```bash
echo "fs.ls /buckets/mlflow-artifacts/1/models" | ./weed shell -master=127.0.0.1:9333 -filer=127.0.0.1:8888
```

You should see a folder whose name begins with `m-`. That is your model.

### 7. The better fix: let the server carry the files

Now every client works, but every client needs the secret. Start another server on port 5003 that carries the files itself:

```bash
AWS_ACCESS_KEY_ID=practice-key AWS_SECRET_ACCESS_KEY=practice-secret \
MLFLOW_S3_ENDPOINT_URL=http://localhost:8333 \
nohup mlflow server --port 5003 \
  --backend-store-uri "sqlite:///$PWD/day29-proxied.db" \
  --artifacts-destination s3://mlflow-artifacts/ \
  > day29-proxied.log 2>&1 &
```

When it answers, run the test **without any keys**:

```bash
MLFLOW_TRACKING_URI=http://localhost:5003 python smoke.py
```

```text
round trip finished
```

### 8. Clean up

```bash
pkill -f "mlflow server.*5002"
pkill -f "mlflow server.*5003"
kill "$(cat weed.pid)"
export MLFLOW_TRACKING_URI=http://localhost:5000
```

`pkill -f` stops programs whose command line matches the text. If you used Docker, also run `docker rm -f mlflow-db`.

## What I verified

I rebuilt the lab with real PostgreSQL and SeaweedFS servers:

| Setup | Client has storage keys? | Result |
|---|---|---|
| Direct upload, as in the lab | No | `NoCredentialsError` |
| Direct upload, as in the lab | Yes | Works |
| Upload through the server | **No** | **Works** |

For this page I repeated all three with SQLite and SeaweedFS, on other port numbers, and got the same results. I did not re-run the Docker command.

## What went wrong for me

In the lab, the server's start script had no keys, no endpoint, and no S3 address. I fixed all of that, restarted the server, and ran the test. It still failed with `NoCredentialsError`.

I had fixed the program I was thinking about, not the program that was failing. The traceback came from my script, so no change to the server could help. Setting the same three variables in my own terminal solved it.

## Common mistakes

| Mistake | Result | Fix |
|---|---|---|
| Keys only on the server, with direct upload | `NoCredentialsError` in the client | Give the client keys, or use the proxied way |
| Keys but no `MLFLOW_S3_ENDPOINT_URL` | The client contacts **Amazon** instead of your server. I got `InvalidAccessKeyId` | Set the endpoint |
| `postgresql://` without a driver | With a recent SQLAlchemy: `No module named 'psycopg'`, and the server does not start | Write `postgresql+psycopg2://` |
| Changing the storage and testing with an old experiment | Files still go to the old place | Create a new experiment |

The second row deserves attention. A missing address does not cause an "address missing" error. The library falls back to Amazon, and the message about a wrong key sends you in the wrong direction.

## In real projects

- **Prefer the proxied way.** Replace `--default-artifact-root s3://...` with `--artifacts-destination s3://mlflow-artifacts/`. A secret on one server is easier to protect and to change than a secret on twenty laptops.
- **Know its price.** Every file passes through the MLflow server. With very large models and many users, this can make it slow.
- **An experiment remembers its storage location** from the day it was created. A new server flag affects new experiments only.
- **Never write keys into a script that is saved in Git.** This start script takes them from the environment. [Module 5](../../05-features-secrets-data-quality/) covers secret stores.
- **Test both halves.** A health check on the server says nothing about the storage. Run a smoke test that writes a model and reads it back.

## Check your understanding

<details>
<summary>1. Metrics arrive but models do not. What does that tell you?</summary>

The path to the server and its database works. The path to the storage does not. They are separate, so look at the storage address, the keys, and which program uploads.
</details>

<details>
<summary>2. You export the keys in terminal A. Your script runs in terminal B. Does it have them?</summary>

No. Variables are passed only to programs started from the same terminal.
</details>

<details>
<summary>3. With the proxied way, what address does the client see for its files?</summary>

`mlflow-artifacts:/...`. That tells it to send the files to the MLflow server, not to the storage.
</details>

## Exercises

1. In step 6, leave out the endpoint variable but keep the made-up keys. Which server answers, and how can you tell?
2. Use `mlflow.get_experiment_by_name("test-remote").artifact_location` to print the location on both servers. Explain the difference.
3. Extend `smoke.py` so that it loads the model again and calls `predict`. Why is this a stronger test?

## Summary

MLflow keeps records in a database and files in storage, and the two take different paths. With direct upload, the client carries the files and needs the keys. With proxied upload, only the server does. When something fails, first find out which program raised the error.

**Next:** [Day 30](../day-30-serve-and-monitor/) puts the model online.
