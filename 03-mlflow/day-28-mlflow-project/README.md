# Day 28: Fix a Broken MLflow Project and Re-Run It

**Symptom:** `mlflow run` fails in three different ways.
**Root cause:** missing parameters, no `main` entry point, and a missing tool.
**Tools:** MLflow Projects

## Problem

The `MLproject` file did not pass all four parameters to `train.py`, and one flag had the wrong name.

## Fix

```yaml
command: >-
  python train.py
  --n_estimators {n_estimators}
  --max_depth {max_depth}
  --test_size {test_size}
  --random_seed {random_seed}
```

```bash
mlflow run . -e train --env-manager=local --experiment-name trainer \
  -P n_estimators=200 -P max_depth=10
```

Full files: [`MLproject`](solution/MLproject), [`train.py`](solution/train.py)

## What went wrong on the way

1. **`Could not find main among entry points ['train']`.** MLflow runs `main` unless told otherwise. I added `-e train`.
2. **`FileNotFoundError: ... 'None'`.** MLflow tried to build a separate Python environment, but the tool it uses was not installed. `--env-manager=local` uses the current environment.

## Verify

The [tests](../../tests/test_mlflow.py) reproduce the first error, then confirm that the `-P` values arrive.

## Lesson

The second message was misleading. Nothing was named "None": MLflow had looked for a program, found nothing, and tried to run the empty result. The useful clue was higher up, in the `_install_python` line.

## Production notes

*Added afterwards; not part of the lab.*

- **`--env-manager=local` gives up reproducibility**, which is the main reason to use a project. It suits a container that already has fixed versions. Elsewhere, add a `python_env.yaml` file.
- Mark parameters as `required=True` in `train.py`. A forgotten one then stops the run instead of quietly using a default.
