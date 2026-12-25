# Day 15: Parameterize a DVC Pipeline

**Symptom:** `Parameters 'n_estimators' are missing from 'params.yaml'`
**Root cause:** the name in `dvc.yaml` had no matching key in `params.yaml`.
**Tools:** DVC

## Problem

The `train` stage used `n_estimators` from `params.yaml`, but DVC could not find that key. My notes do not record the original wrong key.

## Fix

```yaml
# params.yaml
n_estimators: 100
```

```yaml
# dvc.yaml, in the train stage
params:
  - n_estimators
```

Full file: [`solution/params.yaml`](solution/params.yaml). The complete pipeline is in [Day 16](../day-16-dvc-metrics/).

## Verify

Change the value to 200 and run `dvc repro` again. Only `train` should run, and `dvc.lock` should record 200. The [tests](../../tests/test_dvc.py) check both, using stand-in scripts.

## Lesson

Settings belong in a file, not in the code. DVC then knows which stages a setting affects and re-runs only those.

## Production notes

*Added afterwards; not part of the lab.*

- DVC tracks a setting only if a stage lists it. If the code reads a key that is not listed, changing it **re-runs nothing** and you keep an old model.
- Validate settings at the start of the script. DVC checks that the key exists, not that the value makes sense.
- Group settings as the project grows, for example `train.n_estimators`.
