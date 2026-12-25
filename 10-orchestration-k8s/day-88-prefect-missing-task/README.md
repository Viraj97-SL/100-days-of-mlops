# Day 88: Fix a Missing `@task` Decorator in a Prefect Flow

**Symptom:** the flow finishes, but one step is missing from the Prefect graph.
**Root cause:** the step is a plain function, not a Prefect task.
**Tools:** Prefect 3.x

## Problem

The `fraud-pipeline` deployment ran `prep`, `train` and `evaluate`, but the flow-run graph showed only `prep` and `train`.

## Root cause

`evaluate` had no `@task` decorator. Prefect builds the graph from task-run records. An undecorated function still executes inside the flow, but creates no record, so it is invisible.

## Fix

```diff
+@task(name="evaluate")
 def evaluate(model: str) -> float:
```

Full file: [`solution/fraud_pipeline.py`](solution/fraud_pipeline.py). I then redeployed and triggered a Quick Run. The running process had to be restarted first, because `serve()` keeps using the code it started with:

```bash
cd /root/code/prefect
make                                      # the lab's Makefile; its contents are not in my notes
tail -n 20 /var/log/prefect-serve.log
```

## Verify

[`tests/test_day_88_prefect.py`](../../tests/test_day_88_prefect.py) runs the flow against a temporary Prefect server, with and without the decorator:

| Version | Final score | Recorded task runs |
|---|---|---|
| Broken | 0.75 | `prep`, `train` |
| Fixed | 0.75 | `prep`, `train`, `evaluate` |

## Lesson

A correct result does not prove a step is observable. The score was the same both times.

## Production notes

*Added afterwards; not part of the lab.*

- Untracked steps also lose task-level retries, timeouts and caching.
- Use Prefect's `get_run_logger()` or `log_prints=True` so output reaches the UI. Plain `print` only reaches the process output.
