# Day 88: Fix a Missing `@task` Decorator in a Prefect Flow

**Time:** 35 minutes · **Tools:** Prefect 3

## What you will learn

- How Prefect turns Python functions into a tracked pipeline
- What a decorator is
- The difference between a flow, a task, a run and a deployment
- Why a correct result does not prove that a step is being watched

## The problem

The team is trying a second orchestrator called Prefect. A teammate wrote a flow with three steps: `prep`, `train` and `evaluate`. It runs without errors, and it returns the right score.

But the graph on Prefect's web page shows only two boxes: `prep` and `train`. The third step is missing. Did it run? If it becomes slow or fails one day, who will notice?

Your job is to find out why `evaluate` is invisible, and to get a run whose graph shows all three steps.

## Theory

### Two styles of orchestrator

| | Argo Workflows | Prefect |
|---|---|---|
| You write | YAML | Python |
| A step is | A pod with its own container | A Python function |
| Order comes from | Dependencies that you declare | The order in which your code runs |
| Needs | A Kubernetes cluster | Python, and a server to store the history |

Argo suits steps in different languages with different images. Prefect suits a team that already has Python functions. Both do the same basic job: run the steps and remember what happened.

### Decorators

A **decorator** is a line that starts with `@`, placed directly above a function. It wraps the function in extra behaviour, without changing the code inside.

```python
@task(name="train")
def train(data):
    ...
```

After this, `train` is not a plain function any more. When you call it, Prefect's wrapper runs first. It writes down "train started", runs your code, and then writes down "train completed". Think of a visitor book at a reception desk. Everyone who goes past the desk gets a line in the book. Somebody who uses the side door is also in the building, but the book does not know it.

A function without `@task` uses the side door.

### The words you need

| Word | Meaning |
|---|---|
| **Flow** | The whole pipeline: a function with `@flow` |
| **Task** | One tracked step: a function with `@task` |
| **Flow run / task run** | One execution of it. This is the line in the visitor book |
| **Prefect server** | Stores the runs and shows them on a web page |
| **Deployment** | A flow that is registered with the server, so that it can be started from the web page or on a schedule |

### Where the graph comes from

Prefect does not read your code and draw it. It draws the graph from the **task runs that were recorded**. No record, no box.

So the graph does not show "what your program did". It shows "what Prefect was told about". Usually these are the same. Today they are not.

## Step by step

### 1. Install Prefect

```bash
cd 10-orchestration-k8s/day-88-prefect-missing-task
python3 -m venv ~/prefect-env
source ~/prefect-env/bin/activate
pip install "prefect>=3,<4"
```

### 2. Start a server

Open a second terminal, activate the same environment there, and run:

```bash
prefect server start
```

Leave it running. Its web page is at <http://127.0.0.1:4200>. In the first terminal, tell Prefect where the server is:

```bash
export PREFECT_API_URL=http://127.0.0.1:4200/api
```

### 3. Make the broken version

```bash
mkdir -p ~/prefect-practice
cp solution/fraud_pipeline.py ~/prefect-practice/
cd ~/prefect-practice
sed '/@task(name="evaluate")/d' fraud_pipeline.py > broken_pipeline.py
```

You now have two files in a practice folder: the solution, and a copy without one line. Look at both functions in `broken_pipeline.py`:

```python
@task(name="train")
def train(data: dict) -> str:
    ...


def evaluate(model: str) -> float:
    ...
```

### 4. Run it and read the output

```bash
python -c "from broken_pipeline import fraud_pipeline; fraud_pipeline()"
```

`python -c` runs one line of code. We import the flow and call it like any function. This is the output, without the time at the start of each line:

```text
Flow run 'expert-sawfly' - Beginning flow run 'expert-sawfly' for flow 'fraud-pipeline'
[prep] preparing training data
Task run 'prep-f5e' - Finished in state Completed()
[train] fitting model on 100 rows from /tmp/train.csv
Task run 'train-da9' - Finished in state Completed()
[evaluate] scoring model model-v1
[flow] final score=0.75
Flow run 'expert-sawfly' - Finished in state Completed()
```

Compare the steps. After `[prep]` and `[train]` there is a line from Prefect that starts with `Task run`. After `[evaluate]` there is none. The function printed its message, so it **did run**. Prefect never heard about it.

### 5. Fix it

```diff
+@task(name="evaluate")
 def evaluate(model: str) -> float:
```

The file `fraud_pipeline.py` contains this line. Run it in the same way:

```bash
python -c "from fraud_pipeline import fraud_pipeline; fraud_pipeline()"
```

```text
[evaluate] scoring model model-v1
Task run 'evaluate-7b7' - Finished in state Completed()
[flow] final score=0.75
```

Open the web page, choose the newest flow run, and you will see three boxes.

### 6. Compare the two versions

[`tests/test_day_88_prefect.py`](../../tests/test_day_88_prefect.py) does this automatically, against a temporary server:

| Version | Final score | Recorded task runs |
|---|---|---|
| Broken | 0.75 | `prep`, `train` |
| Fixed | 0.75 | `prep`, `train`, `evaluate` |

The score is the same both times. **A test that checks only the result would never find this bug.**

### 7. Run it as a deployment

In the lab, the flow was not started by hand. The last lines of [`solution/fraud_pipeline.py`](solution/fraud_pipeline.py) register it with the server:

```python
if __name__ == "__main__":
    fraud_pipeline.serve(name="fraud-pipeline", tags=["lab"])
```

`serve()` creates a deployment, then keeps running and waits for work.

```bash
python fraud_pipeline.py
```

In another terminal, with the environment active and `PREFECT_API_URL` set:

```bash
prefect deployment run fraud-pipeline/fraud-pipeline
```

The name has two parts: the flow and the deployment. Here they are the same. The button **Quick Run** on the web page does the same thing.

### 8. Restart after every change

There is a trap here. A check for this lesson started the broken version with `serve()`, corrected the file while it was running, and started another run. The new run **still** had no record of `evaluate`.

`serve()` keeps using the code that it loaded when it started. Saving the file is not enough. Stop the process with Ctrl+C and start it again. In the lab, a prepared `make` command did this, and I looked at the log to check that the new process was running:

```bash
make
tail -n 20 /var/log/prefect-serve.log
```

(These two commands belong to the lab. I did not keep a copy of its Makefile.)

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Forgetting `@task` | The step runs but is invisible | Add the decorator |
| Editing the file while `serve()` runs | The old code keeps running | Restart the process |
| `PREFECT_API_URL` not set in this terminal | Your runs are not on the web page you are looking at | Set it in every terminal |
| Putting `@task` on every tiny helper | A graph with hundreds of boxes | Track steps that you would want to retry or time |

## In real projects

- **A task is more than a box in a graph.** Retries, timeouts and caching are settings of `@task`. A plain function has none of them: `@task(retries=3)` can repeat a failed download by itself.
- **Send your messages to the server.** `print` writes only to the terminal of the process. Use Prefect's `get_run_logger()`, or `@flow(log_prints=True)`, so that the text appears on the web page.
- **Test the record, not only the result.** If your team relies on the graph, check that the expected task runs exist, as the test above does.

## Check your understanding

<details>
<summary>1. In the broken version, did <code>evaluate</code> run?</summary>

Yes. It printed its message and returned 0.75. Only the record was missing.
</details>

<details>
<summary>2. You add the decorator, save the file, and click Quick Run. The graph is still wrong. Why?</summary>

The process that runs `serve()` still has the old code in memory. Restart it.
</details>

<details>
<summary>3. <code>evaluate</code> sometimes fails because of the network. Can Prefect retry it in the broken version?</summary>

It cannot retry only that step, because it does not know that the step exists. It sees an error in the flow itself.
</details>

## Exercises

1. Add `log_prints=True` to `@flow(...)`. Run it again and find the printed lines on the web page.
2. Give `evaluate` the setting `retries=2` and make it raise an error on purpose. How many attempts do you see?
3. Remove the decorator from `train` instead. Predict the recorded tasks before you run it.

## Summary

Prefect tracks only the functions that you mark with `@task`. A function without it still runs, but it leaves no record, so it cannot be seen, retried or timed. A correct result does not prove that you can observe how it was made.

**Next:** [Day 89](../day-89-argo-fan-out/) goes back to Argo and trains several models at the same time.
