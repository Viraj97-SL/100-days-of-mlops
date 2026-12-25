# Day 30: End-to-End MLflow: Register, Serve, and Monitor the Champion

**Symptom:** the health check returns status `000`.
**Root cause:** nothing was answering on the port yet, and my script was incomplete.
**Tools:** MLflow, Bash, curl

## Fix

1. Register the run with the best F1 (`improved`) as `fraud-detector-v2`, with the alias `champion`.
2. Serve it:

```bash
export MLFLOW_TRACKING_URI=http://localhost:5000
nohup mlflow models serve -m "models:/fraud-detector-v2@champion" \
  --port 5001 --env-manager=local > /tmp/serve.log 2>&1 &
```

3. Check it with [`monitor.sh`](solution/monitor.sh), which exits with 0 only when the model is healthy.

## What went wrong on the way

- **The script was cut off.** Pasting a long block into the terminal lost several lines, including the `if` statement.
- **Status `000`.** This is not an HTTP status. It means `curl` got no answer at all.
- **An almost empty log.** It contained only `nohup: ignoring input`.

My notes end before the final successful check, so I repeated these steps later. The server took about 6 seconds to answer, and until then the log was empty and the check returned `000`. My first checks were probably just too early.

## Verify

```bash
until bash monitor.sh; do sleep 2; done
curl http://localhost:5001/invocations \
  -H 'Content-Type: application/json' -d '{"inputs": [[0.5]]}'
```

The [tests](../../tests/test_mlflow.py) check the script against a healthy and an unhealthy server.

## Lesson

"Not ready yet" and "broken" look the same at first. Wait and retry for a set time before investigating.

## Production notes

*Added afterwards; not part of the lab.*

- `/health` shows that the server is running, not that its predictions are right. Send a known example and check the answer too.
- Give `curl` a time limit. Without one, a stuck server also makes the monitor hang.
- Save long scripts in an editor instead of pasting them into the terminal.
