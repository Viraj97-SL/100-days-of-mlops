# Day 30: End-to-End MLflow: Register, Serve, and Monitor the Champion

**Time:** 45 minutes · **Tools:** MLflow, Bash, curl

## What you will learn

- What it means to serve a model
- How an HTTP request and its status code work
- What a health check can and cannot tell you
- How exit codes let programs react to each other
- How to tell "not ready yet" from "broken"

## The problem

The fraud team has three trained models in an experiment. The payment system is written in another programming language and runs on another computer. It cannot load a Python model. It needs an **address** to which it can send a payment and get an answer back.

The operations team adds a condition: they will not run anything that they cannot watch. They want a small script that says "healthy" or "not healthy", in a form that other programs understand.

You are done when:

1. the best of the three models is registered as `fraud-detector-v2`, with the alias `champion`
2. it answers requests on port 5001
3. `monitor.sh` reports success when the model is up, and failure when it is not

## Theory

### Serving

**Serving** a model means running a program that keeps the model in memory, waits for data, and sends back predictions. There are two common styles:

| | Batch ([Day 27](../day-27-registry-preprocessing/)) | Online (today) |
|---|---|---|
| Starts | On a schedule | Runs all the time |
| Input | A file with many rows | One small request |
| Answer | Minutes or hours later | At once |
| Example | A nightly report | Approving a card payment |

### HTTP in five minutes

**HTTP** is the language of web browsers and web servers. A client sends a **request**, and the server sends a **response**.

A request has:

- a **method**: `GET` means "give me something", `POST` means "here is some data"
- a **path**: which part of the server you want, such as `/health`
- **headers**: extra facts, such as the format of the data
- sometimes a **body**: the data itself, here written as **JSON**, a text format for structured data

A response has a **status code** and usually a body. The first digit tells you most of it:

| Code | Meaning | Whose fault? |
|---|---|---|
| `200` | OK | |
| `400` | The request is wrong | The caller |
| `404` | There is nothing at this path | The caller |
| `500` | The server had an error | The server |
| `503` | The server cannot answer now | The server |

An MLflow model server has two paths that matter today: `/health` and `/invocations`. The second one makes predictions.

### Status 000 is not a status

`curl` can print the status code of a response. If there is **no response at all**, it prints `000`. No server ever sends that. It means that the conversation never took place: nothing listens on the port, the name is wrong, or the time ran out.

Think of a phone call. `500` is someone who picks up and says "we have a problem". `000` is a phone that nobody answers.

### Health checks

A **health check** is a small, cheap question that you ask again and again: "are you there?" It proves that the server runs. It does **not** prove that the predictions are right. A shop with its lights on may still sell the wrong goods.

### Exit codes

When a command-line program ends, it leaves behind a number between 0 and 255, its **exit code**:

- **0** means success
- anything else means failure

This is how programs understand each other without reading text. `$?` holds the code of the last command. Many tools act on it: `if`, `until`, `&&`, CI systems, and Kubernetes. A monitoring script that prints "failed" and then exits with 0 has told every machine that all is well.

### Starting takes time

A model server has to load Python, load libraries, download the model and open its port. Until then, nothing answers. From outside, a server that is **still starting** looks the same as one that has **crashed**.

The way to tell them apart is to wait and ask again, with a limit. If it answers, it was slow. If the limit passes, read the log.

```mermaid
flowchart LR
  A["Ask /health"] --> B{"200?"}
  B -->|"yes"| C["Ready"]
  B -->|"no"| D{"Time left?"}
  D -->|"yes"| E["Wait 2 seconds"] --> A
  D -->|"no"| F["Read the log"]
```

## Step by step

Your [Day 20 server](../day-20-mlflow-server/) must be running on port 5000, and [`MLFLOW_TRACKING_URI`](../README.md#every-time-you-open-a-new-terminal) must be set. The address also matters for the serving command: it uses it to look up `champion`.

### 1. Train three candidates

```bash
python "$REPO/03-mlflow/day-30-serve-and-monitor/start/train_pipelines.py"
```

```text
baseline: f1_score=0.74
improved: f1_score=0.77
regression: f1_score=0.31
```

[`start/train_pipelines.py`](start/train_pipelines.py) uses what you learned: each model is a **pipeline** that scales its own input (Day 27) and carries a **signature** (Day 26). It logs three runs to `fraud-detection-v2`. The word `regression` here means "a step backwards": a model that became worse.

### 2. Register the winner

Save this as `register_best.py`:

```python
import mlflow

client = mlflow.MlflowClient()
experiment = client.get_experiment_by_name("fraud-detection-v2")
best = client.search_runs(
    [experiment.experiment_id], order_by=["metrics.f1_score DESC"], max_results=1
)[0]
version = mlflow.register_model(f"runs:/{best.info.run_id}/model", "fraud-detector-v2")
client.set_registered_model_alias("fraud-detector-v2", "champion", version.version)
print(best.info.run_name, "is now champion, version", version.version)
```

This is Day 23 (search) and Day 25 (register, alias) in ten lines.

```bash
python register_best.py
```

The last line should be `improved is now champion, version 1`.

### 3. Serve it

```bash
nohup mlflow models serve \
  -m "models:/fraud-detector-v2@champion" \
  --port 5001 \
  --env-manager=local \
  > serve.log 2>&1 &
echo $! > serve.pid
```

- `-m` is the address of the model. The alias means that this command stays the same for every future version.
- `--env-manager=local` uses the current environment ([Day 28](../day-28-mlflow-project/)).
- The rest is the background pattern from Day 20.

There are now two servers. Port 5000 is the notebook with all records. Port 5001 is one model that answers questions.

### 4. Read the monitor script

[`solution/monitor.sh`](solution/monitor.sh):

```bash
URL="${1:-http://localhost:5001/health}"
STATUS=$(curl -s -o /dev/null --max-time 5 -w "%{http_code}" "$URL")

if [ "$STATUS" = "200" ]; then
  echo "Endpoint is healthy (200 OK)."
else
  echo "Endpoint failed or is down (status: $STATUS)."
  exit 1
fi
```

- `${1:-...}` is the first argument, or a default if you give none.
- `$( ... )` runs a command and keeps its output.
- `-s` hides the progress display. `-o /dev/null` throws the body away. `-w "%{http_code}"` prints only the status code.
- `--max-time 5` gives up after five seconds. Without it, a server that accepts the call and never answers would make the monitor hang as well.
- `exit 1` reports failure. If the script reaches its end normally, the code is 0.

### 5. Ask too early, then wait

```bash
bash "$REPO/03-mlflow/day-30-serve-and-monitor/solution/monitor.sh"
echo "exit code: $?"
```

If you are quick, you get:

```text
Endpoint failed or is down (status: 000).
exit code: 1
```

Now wait properly, with a limit:

```bash
for attempt in $(seq 30); do
  bash "$REPO/03-mlflow/day-30-serve-and-monitor/solution/monitor.sh" && break
  sleep 2
done
```

`seq 30` counts from 1 to 30. `&& break` leaves the loop when the script exits with 0. This works only because the script uses its exit code correctly. The limit is about one minute. For me the server answered after about 6 seconds.

### 6. Ask for a prediction

```bash
curl http://localhost:5001/invocations \
  -H 'Content-Type: application/json' \
  -d '{"dataframe_records": [
        {"amount": 3500, "hour": 23, "num_tx_past_day": 8},
        {"amount": 20, "hour": 12, "num_tx_past_day": 1}]}'
```

```text
{"predictions": [1, 0]}
```

- `-H` adds a header that says "the body is JSON".
- `-d` sends a body, and it makes `curl` use `POST`.
- `dataframe_records` tells MLflow that a list of rows follows.

The large late payment is flagged, and the small one at noon is not. Any programming language can send this request. The caller does not need Python, and does not need to know about scaling.

### 7. Send a bad request

```bash
curl -i http://localhost:5001/invocations \
  -H 'Content-Type: application/json' \
  -d '{"dataframe_records": [{"amount": 3500, "hour": 23}]}'
```

`-i` also shows the status and headers. The answer starts with `HTTP/1.1 400 Bad Request`, and the message contains `Model is missing inputs ['num_tx_past_day']`. Your signature from Day 26 is at work. The code is 400, not 500, because the caller made the mistake.

### 8. Stop it and ask the monitor

```bash
kill "$(cat serve.pid)"
sleep 3
bash "$REPO/03-mlflow/day-30-serve-and-monitor/solution/monitor.sh"
echo "exit code: $?"
```

Status `000`, exit code 1. A monitor that you have never seen fail is a monitor that you cannot trust. The [tests](../../tests/test_mlflow.py) check the script against a server that answers 200 and one that answers 503.

## What went wrong for me

**The script was cut off.** I pasted a long block into the terminal. Several lines disappeared on the way, including the whole `if` statement. I ran the damaged file before I looked at it.

**The status was `000`.** I repaired the script and got `000` again.

**The log was almost empty.** It contained one line:

```text
nohup: ignoring input
```

I read that as "the server crashed without a message". My notes end there, before a successful check, so I repeated the steps later. The server took about 6 seconds to answer. Until then the log held nothing useful, and the check returned `000`. My first checks were probably too early. The empty log did not mean "crashed". It meant "nothing to say yet".

## Common mistakes

| Mistake | Result | Fix |
|---|---|---|
| Checking once, straight after the start | `000`, and a hunt for a fault that does not exist | Retry with a time limit |
| Retrying without a limit | A broken server makes the script wait for ever | Count the attempts |
| Printing "failed" but exiting with 0 | Every tool believes that all is well | `exit 1` |
| Forgetting `MLFLOW_TRACKING_URI` before serving | The model cannot be found | Set it in that terminal |
| Pasting long scripts into the terminal | Lines go missing | Use an editor, then read the file once |

## In real projects

- **Check an answer, not only the lights.** Send a known payment and compare the prediction with the expected one. This finds a wrong model, which `/health` cannot.
- **Separate "alive" from "ready".** Kubernetes asks two questions: should I restart this, and may I send it traffic? A slow start should delay traffic, not cause a restart. [Module 10](../../10-orchestration-k8s/) covers Kubernetes.
- **Restart the server after moving the alias.** It loaded its model at the start and keeps it.
- **Do not expose this server directly.** It has no login. By default it listens only on `127.0.0.1`. Put it behind a gateway that checks who is calling.

## Check your understanding

<details>
<summary>1. The monitor prints status 000. Name two possible causes.</summary>

The server is still starting, or it has crashed. The port or host name may also be wrong. In every case there was no HTTP answer, so look at the process and its log.
</details>

<details>
<summary>2. The monitor prints status 400 for a request to <code>/invocations</code>. Is the server down?</summary>

No. It received the request, understood it, and refused it. The request is wrong.
</details>

<details>
<summary>3. <code>/health</code> returns 200, but every prediction is "fraud". How is that possible?</summary>

The health check only shows that the server runs. The model may be wrong, or its input may be prepared wrongly. You need a check with a known answer.
</details>

<details>
<summary>4. Why does the script use an exit code when it already prints a message?</summary>

People read the message. Programs read the code. The loop in step 5 would not work without it.
</details>

## Exercises

1. Write `check_prediction.sh`. It sends the first payment from step 6 and exits with 0 only if the answer is `1`.
2. Move `champion` to a different version while the server runs. Show that the predictions change only after a restart.
3. Remove `exit 1` from a copy of the monitor. Run the loop from step 5 with no server. What happens?

## Summary

Serving puts a model behind a web address, so any program can use it. The status code says what the server answered, and `000` says that it did not answer. A useful monitor has a time limit and a correct exit code. Give a new server time to start before you decide that it is broken.

You have now followed one model all the way: recorded, compared, registered, protected, repeated, stored and served.

**Next:** [Day 31](../../04-training/day-31-config-driven/) begins the training module, where the models themselves get better.
