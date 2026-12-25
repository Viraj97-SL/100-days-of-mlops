# Day 21: Log an ML Experiment to MLflow

**Symptom:** `NameError: name 'f1_score' is not defined`
**Root cause:** I passed the metric's name instead of the variable holding its value.
**Tools:** MLflow, scikit-learn

## Problem

Complete a script so that one run records the parameters, two metrics and the model.

## Root cause

The script stored the score in a variable called `f1`. I logged it as if the variable were called `f1_score`.

## Fix

```diff
-mlflow.log_metric("f1_score", f1_score)
+mlflow.log_metric("f1_score", f1)
```

Full file: [`solution/log_experiment.py`](solution/log_experiment.py)

## Verify

The run should show three parameters, two metrics and a model. The [tests](../../tests/test_mlflow.py) check this.

## Lesson

The text in quotes is a label in MLflow. The second argument is a Python value. They do not have to match.

The crash also left a half-finished run behind, because the parameters had already been saved.

## Production notes

*Added afterwards; not part of the lab.*

- Check a run's status before using it. MLflow marks this kind of crash as `FAILED`, but the partial data stays.
- Agree on metric names across the team. `f1` and `f1_score` become two separate columns that you cannot compare.
