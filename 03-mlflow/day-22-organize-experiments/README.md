# Day 22: Create and Organize MLflow Experiments

**Goal:** give each project its own experiment, tagged with the team that owns it.
**Tools:** MLflow

## Fix

I did this lab in the MLflow UI: create the experiment, add a description, then add a `team` tag.

| Experiment | Tag | Description |
|---|---|---|
| `fraud-detection` | `team=ml-platform` | Required |
| `churn-prediction` | `team=analytics` | Not required |

[`solution/create_experiments.py`](solution/create_experiments.py) does the same in code.

## Verify

The [tests](../../tests/test_mlflow.py) run the script twice, to confirm the second run neither fails nor creates duplicates.

## Lesson

The `Default` experiment becomes a mess once projects share it. Separate experiments keep results comparable, and tags show who to ask about them.

## Production notes

*Added afterwards; not part of the lab.*

- Prefer the script to the UI. It can be reviewed and repeated on a new server.
- The description is stored as a tag named `mlflow.note.content`, which is how code can set it.
- An experiment is a way to organise work, not a security boundary. Set permissions separately.
