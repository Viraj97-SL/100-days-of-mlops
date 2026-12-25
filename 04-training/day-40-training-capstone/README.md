# Day 40: Fix and Complete a Five-Stage Training Capstone

**Symptom:** `make train-pipeline` fails, and each fix reveals another problem.
**Root cause:** wrong stage order, the wrong metric, and two unfinished stages.
**Tools:** GNU Make, Optuna, MLflow

```mermaid
flowchart LR
  V["validate"] --> T["tune"] --> S["select"] --> R["register"] --> P["report"]
```

## The four problems

| File | Broken | Fixed |
|---|---|---|
| `Makefile` | Selected a model before training any | `tune` runs before `select` |
| `select_model.py` | Compared accuracy with the F1 limit | Uses `metrics.f1_score` |
| `register.py` | No `staging` alias | Alias set on the new version |
| `report.py` | Wrote an empty report | Combines the results of every stage |

Full files: [`solution/`](solution/). `validate_data.py` and `tune.py` were correct and belong to the lab, so they are not included.

## What went wrong on the way

- **`register.py`:** I used `model_version.version`, but the variable was called `version`.
- **`report.py`:** I pasted example code into the middle of the file. The original `report = {}` came after it, so the correct report was written and then **overwritten with an empty one**.

## Verify

The [tests](../../tests/test_training.py) run the real `Makefile` with stand-ins for the two missing stages. They check the report, the `staging` alias and the number of trials.

## Lesson

The first failure hides the ones behind it. Fix one, run again, and expect another.

The empty report was the most dangerous problem. It would not have stopped the pipeline, so only reading the file would reveal it.

## Production notes

*Added afterwards; not part of the lab.*

- **Never assume success.** An earlier version of my report used `validation.get("status", "ok")`. If the status were missing, it would report "ok". The solution uses `validation["status"]`, which fails instead, and a test covers it.
- Trials from earlier runs are still in the experiment, so an old model can win again. Tag each pipeline run and filter on it.
- Register a model only after it beats the current one, not just a fixed limit.
