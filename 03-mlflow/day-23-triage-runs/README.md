# Day 23: Search, Compare, and Triage MLflow Runs

**Goal:** mark the best of ten runs and flag the weak ones.
**Tools:** MLflow

## Fix

I did this lab in the UI by sorting on `f1_score` and adding tags:

| Runs | `review-status` tag |
|---|---|
| Highest F1, if above 0.85 | `shortlisted` |
| F1 below 0.75 | `rejected` |
| Everything else, including second place | No tag |

[`solution/triage_runs.py`](solution/triage_runs.py) does the same with two searches:

```text
metrics.f1_score > 0.85      sorted, first result only
metrics.f1_score < 0.75
```

## Verify

The [tests](../../tests/test_mlflow.py) include a run at exactly 0.75 and a strong second place. Neither should be tagged.

## Lesson

Mistakes happen at the edges. "Below 0.75" leaves out 0.75 itself, and only one run can be the best, even when several pass the limit.

## Production notes

*Added afterwards; not part of the lab.*

- Tag runs instead of deleting them. A failed idea is still useful to the next person.
- Remove old tags before re-running the script. A previous winner would otherwise stay `shortlisted`.
- One metric is rarely enough. Check speed, model size and results for important groups too.
