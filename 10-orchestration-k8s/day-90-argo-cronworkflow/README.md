# Day 90: Automated Retraining with Argo CronWorkflow

**Goal:** run a retraining workflow automatically on a schedule.
**Tools:** Argo Workflows

## Problem

`fraud-retraining` had no `schedules` entry, and its container was a stub that exited with status 1.

## Fix

```yaml
spec:
  schedules:
    - "* * * * *"          # every minute, for the lab only
  timezone: "Etc/UTC"
  concurrencyPolicy: Forbid
```

I replaced the stub with a placeholder retraining step that exits 0. Full file: [`solution/fraud-retraining.yaml`](solution/fraud-retraining.yaml)

## Verify

In the lab, six child workflows started 60 seconds apart and went from `Running` to `Succeeded` in 10 to 34 seconds.

The number in a child's name is its scheduled time as a Unix timestamp:

```bash
date -u -d @1797969840   # fraud-retraining-1797969840 -> 2026-12-22 20:04:00 UTC
```

## Lesson

A CronWorkflow is a schedule plus a normal workflow spec. `concurrencyPolicy: Forbid` skips a run if the previous one is still going.

## Production notes

*Added afterwards; not part of the lab.*

- Argo labels every scheduled run, so you can list them with `kubectl get workflows -n argo -l workflows.argoproj.io/cron-workflow=fraud-retraining`.
- `schedules` (a list) needs Argo Workflows 3.6 or later. Older versions use the single `schedule` field.
- Retraining every minute is only for demonstration. Use a realistic interval, or trigger on drift.
- Alert when no run has succeeded recently. A schedule that silently stops produces no failed run to notice.
- Retraining should not mean deployment. Put an evaluation gate before promotion.
