# Day 24: Enable MLflow Autologging

**Goal:** record a training run without writing any log calls.
**Tools:** MLflow, scikit-learn

## Fix

```python
mlflow.set_experiment("autolog-demo")
mlflow.autolog()  # must come before fit()
```

Full file: [`solution/autolog_experiment.py`](solution/autolog_experiment.py)

## Verify

The run should list settings the script never mentions, such as `solver` and `tol`. The [tests](../../tests/test_mlflow.py) check for them.

## Lesson

Autologging records the default values as well as the ones you set. That matters because defaults can change between library versions.

## Production notes

*Added afterwards; not part of the lab.*

- Autologged metrics are measured on the **training data**. Log your own test metrics too, or the results will look too good.
- It records what the library knows about, not your data version or business context. Add those yourself.
- During large searches, saving every model fills storage quickly. Use `mlflow.sklearn.autolog(log_models=False)`.
