# Day 36: Fix a Multi-Model Bake-Off in the MLflow Compare View

**Symptom:** the winner's report does not say which model won.
**Root cause:** the `model_type` field was missing.
**Tools:** MLflow

## Problem

Three models (random forest, gradient boosting and logistic regression) are trained and logged. A script then writes the winner to `winner.json`.

## Fix

```diff
 report = {
+    "model_type": winner["tags.candidate"],
     "run_id": winner["run_id"],
     "f1_score": float(winner["metrics.f1_score"]),
 }
```

The task also said the wrong winner was chosen. When I first copied the script, it already sorted by `metrics.f1_score DESC`, so I may have fixed that part by then.

Full file: [`solution/bakeoff.py`](solution/bakeoff.py)

## Verify

The [tests](../../tests/test_training.py) give the highest score to a model that is neither first nor last, then check that it wins.

## Lesson

A run ID is precise, but means nothing to a reader. A report should answer the obvious question, "which model won?", without a second lookup.

## Production notes

*Added afterwards; not part of the lab.*

- **Old runs can win.** The search covers every run ever logged, so last month's result on easier data may come first. Tag each comparison with an ID and filter on it.
- Compare models on the same data split, or the scores are not comparable.
- When scores are close, choose the simpler model. It is easier to explain and run.
