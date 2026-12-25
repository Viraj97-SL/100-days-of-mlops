# Day 35: Fix a Broken Optuna Tuner with MLflow Logging

**Symptom:** no trials appear in MLflow, and the saved settings are the worst ones.
**Root cause:** no logging, and a search in the wrong direction.
**Tools:** Optuna, MLflow, scikit-learn

## Fix

```diff
-optuna.create_study(direction="minimize")
+optuna.create_study(direction="maximize")
```

Each trial also needs its own run:

```python
with mlflow.start_run():
    mlflow.log_params(params)
    ...
    mlflow.log_metric("f1_score", score)
```

Full file: [`solution/tune.py`](solution/tune.py)

## What went wrong on the way

My first attempt failed because the score was never logged:

> tune.py does not call `mlflow.log_metric(...)`. Each trial's mean F1 must be logged as a metric named f1_score.

## Verify

The [tests](../../tests/test_training.py) run the search both ways. With `maximize`, the saved settings have the best score. With `minimize`, they have the **worst**, and there is no error.

## Lesson

Optuna minimises by default, which suits errors and losses. Scores such as F1 and accuracy need `maximize`. Nothing warns you if you choose the wrong one.

## Production notes

*Added afterwards; not part of the lab.*

- Give the sampler a seed: `TPESampler(seed=42)`. The solution does. Without it, each search tries different settings.
- **The best score from a search is too optimistic**, because you picked the luckiest of 20. Test the winner on data the search never saw.
- Save the study to a database (`storage=...`) so that a long search can resume after a crash.
