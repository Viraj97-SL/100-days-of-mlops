# Day 38: Fix a Parallel-Training Bake-Off (n_jobs Backend)

**Symptom:** "serial" and "parallel" training take the same time.
**Root cause:** both runs used one worker.
**Tools:** scikit-learn, MLflow

## Fix

```diff
-N_JOBS_VALUES = [1, 1]
+N_JOBS_VALUES = [1, -1]

-mlflow.log_param("n_jobs", "all")
+mlflow.log_param("n_jobs", n_jobs)
```

`-1` means every available CPU. The second change matters too: the log said "all" for both runs, whatever had really happened.

Full file: [`solution/train_parallel.py`](solution/train_parallel.py)

## What went wrong on the way

I put the speedup calculation in the wrong place, and a review caught it before I submitted. I later tested both wrong positions:

| Position | Error |
|---|---|
| Inside the current run | `Run with UUID ... is already active` |
| Inside the loop, after the run | `KeyError: -1`, because the parallel time does not exist yet |

It belongs after the loop, when both times are known.

## Verify

The [tests](../../tests/test_training.py) check that both settings are logged and that the speedup matches the two times.

## Lesson

Log what the program used, not what you meant it to use. A fixed label hid this bug.

## Production notes

*Added afterwards; not part of the lab.*

- **`-1` can be wrong inside a container.** Depending on the setup, it may count the whole machine's CPUs instead of your share. Set a number that matches your CPU limit.
- Avoid parallel inside parallel. Running both a parallel search and parallel models can be slower than either one.
- Repeat a timing test several times, and use the median.
