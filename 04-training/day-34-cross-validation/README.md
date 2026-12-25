# Day 34: Fix a Broken Cross-Validation Loop (Stratified + Aggregates)

**Goal:** record each cross-validation fold separately, grouped under one parent.
**Tools:** scikit-learn, MLflow

## Fix

```python
with mlflow.start_run(run_name="cv-parent"):
    for index, (train, test) in enumerate(cv.split(X, y), start=1):
        ...
        with mlflow.start_run(run_name=f"fold-{index}", nested=True):
            mlflow.log_param("fold", index)
            mlflow.log_metrics(fold)
```

Full file: [`solution/cross_validate.py`](solution/cross_validate.py)

```mermaid
flowchart TD
  P["cv-parent: mean and spread"] --> A["fold-1"] & B["fold-2"] & C["fold-3"] & D["fold-4"] & E["fold-5"]
```

## Verify

The [tests](../../tests/test_training.py) check that five runs belong to the parent, and that the reported average matches them.

## Lesson

- `nested=True` keeps five folds from looking like five unrelated experiments.
- `StratifiedKFold` keeps the share of fraud the same in every fold. A plain split could leave one with almost none.
- Read the spread, not just the average. A large spread means the model depends on which data it sees.

## Production notes

*Added afterwards; not part of the lab.*

- Fit scaling and other preprocessing **inside** each fold, using a `Pipeline`. Fitting on all the data first leaks the test fold into training.
- If fraud patterns change over time, use `TimeSeriesSplit`. Random folds let the model learn from the future.
- Keep all of one customer's records in the same fold with `GroupKFold`.
