# Day 25: Register, Version, and Manage Model Lifecycle

**Goal:** register two models and mark which one is in production.
**Tools:** MLflow Model Registry

## Fix

I did this lab in the UI. Order matters, because MLflow numbers versions as they are registered.

| Version | Run | F1 | Alias |
|---|---|---|---|
| 1 | `baseline` | 0.80 | `challenger` |
| 2 | `improved` | 0.89 | `champion` |

[`solution/register_models.py`](solution/register_models.py) does the same in code.

## What went wrong on the way

I could not find the **Register Model** button. My instructions pointed to the run's Artifacts tab, but in this version of MLflow the model was listed on the run's **Overview** tab instead.

## Verify

The [tests](../../tests/test_mlflow.py) check that each alias points to the right version.

## Lesson

An alias is a movable label. Code loads `models:/fraud-detector@champion`, so releasing a new model means moving the label, not changing the code.

## Production notes

*Added afterwards; not part of the lab.*

- Rolling back is just as easy: point `champion` at the older version.
- A running service keeps the model it loaded at startup. Moving the alias changes nothing until it reloads.
- Limit who can move `champion`. It is effectively a production release.
