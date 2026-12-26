# Day 90: Automated Retraining with Argo CronWorkflow

**Time:** 35 minutes · **Tools:** Argo Workflows

## What you will learn

- Why models need regular retraining
- How to read and write a cron schedule
- What happens when a run takes longer than the time between two runs
- How to check that a schedule really works

## The problem

Fraud changes. Criminals try new tricks, and a model that was trained in January slowly gets worse. The team retrains it by hand, but only when somebody remembers.

They want the cluster to do it on a fixed schedule. A draft exists, but it has two gaps: it has **no schedule**, so it would never start, and its retraining step is a stub that prints a message and ends with an error.

You are done when new runs appear by themselves, at the right times, and succeed. For this lesson the schedule is every minute, so that you do not have to wait until tomorrow.

## Theory

### Why retrain?

A model learns patterns from old data. When the world changes, those patterns fit less and less. This is called **drift** ([Day 69](../../08-monitoring/day-69-drift-table/)). Retraining with newer data lets the model learn the new patterns.

### Cron

**Cron** is an old Unix program that starts commands at set times. Its way of writing a schedule is used everywhere today. It has five fields:

```text
┌ minute (0-59)
│ ┌ hour (0-23)
│ │ ┌ day of the month (1-31)
│ │ │ ┌ month (1-12)
│ │ │ │ ┌ day of the week (0-6, 0 is Sunday)
* * * * *
```

A star means "every". Read a schedule field by field:

| Schedule | Meaning |
|---|---|
| `* * * * *` | Every minute |
| `0 * * * *` | Every hour, at minute 0 |
| `0 3 * * *` | Every day at 03:00 |
| `0 3 * * 1` | Every Monday at 03:00 |
| `*/15 * * * *` | Every 15 minutes |

A common mistake is `* 3 * * *`. It does not mean "at 3 o'clock". It means "every minute between 03:00 and 03:59", which is 60 runs.

### CronWorkflow

A `CronWorkflow` is an alarm clock with a workflow attached. It has two parts: **when** (the schedule and its rules) and **what** (`workflowSpec`, the same content that you would write in the `spec` of a normal workflow). At each tick, Argo creates a new `Workflow` from it. We call that a child workflow.

```mermaid
flowchart LR
  C["CronWorkflow"] -->|"20:04"| A["Workflow 1"]
  C -->|"20:05"| B["Workflow 2"]
  C -->|"20:06"| D["Workflow 3"]
```

### When runs overlap

Suppose a run starts every minute, but takes 90 seconds. At the next tick, the first run is still busy. `concurrencyPolicy` decides what to do:

| Policy | What happens | Good for |
|---|---|---|
| `Allow` | Both run | Jobs that do not touch the same things |
| `Forbid` | The new one is skipped | Retraining: two runs should not compete |
| `Replace` | The old one is stopped, the new one starts | Jobs where only the newest result matters |

"Skipped" means skipped. `Forbid` does not put the missed run in a queue.

## Step by step

You need the cluster from the [module introduction](../).

```bash
cd 10-orchestration-k8s/day-90-argo-cronworkflow
```

### 1. The schedule and its rules

```yaml
kind: CronWorkflow
metadata:
  name: fraud-retraining
  namespace: argo
spec:
  schedules:
    - "* * * * *"          # every minute, for the lab only
  timezone: "Etc/UTC"
  concurrencyPolicy: Forbid
  startingDeadlineSeconds: 60
  successfulJobsHistoryLimit: 4
  failedJobsHistoryLimit: 2
```

- `schedules` is a list, so one CronWorkflow can have several. The quotes are necessary: in YAML, a star at the beginning has a special meaning.
- `timezone` says which clock to use. "3 o'clock" is a different moment in London and in Delhi.
- `startingDeadlineSeconds: 60` means that if a start is missed, for example because the controller was restarting, Argo may still start it up to 60 seconds late.
- The two history limits say how many finished runs to keep. Without a limit, a run every minute would leave 1,440 workflows per day.

### 2. The work

```yaml
  workflowSpec:
    entrypoint: main
    templates:
      - name: main
        container:
          image: alpine:3.19
          command: [sh, -c]
          args:
            - |
              echo "[retrain] fraud-detector retraining started at $(date -u +%Y-%m-%dT%H:%M:%SZ)"
              sleep 2
              echo "[retrain] done"
              exit 0
```

You know this part from [Day 85](../day-85-first-argo-workflow/). It is a placeholder: it prints the time in UTC and trains nothing. [Day 91](../day-91-argo-mlflow-pipeline/) puts real steps here. The draft ended with `exit 1`, which tells Argo that the step failed.

Full file: [`solution/fraud-retraining.yaml`](solution/fraud-retraining.yaml)

### 3. Start it

```bash
argo lint --offline solution/fraud-retraining.yaml
kubectl apply -f solution/fraud-retraining.yaml
kubectl get cronworkflow fraud-retraining -n argo
```

You do not submit anything. Now the clock does the work.

### 4. Watch the runs appear

```bash
kubectl get workflows -n argo -l workflows.argoproj.io/cron-workflow=fraud-retraining --watch
```

Argo puts this label on every run that it starts from a schedule, so you see only the scheduled runs. Wait for one or two minutes.

In the lab, I saw six child workflows. They started 60 seconds apart, and went from `Running` to `Succeeded` in 10 to 34 seconds. My tests on a real cluster also wait for a scheduled run and check that it succeeds.

### 5. Read the names

One of my runs was called `fraud-retraining-1797969840`. The number is not random. It is the planned time, written as a **Unix timestamp**: the number of seconds since the start of 1970.

```bash
date -u -d @1797969840
```

```text
Tue Dec 22 20:04:00 UTC 2026
```

(On a Mac: `date -u -r 1797969840`.) So the name tells you which tick a run belongs to, even if it started late.

### 6. Stop it

Do not forget this step. A run every minute goes on until you stop it.

```bash
argo cron suspend -n argo fraud-retraining     # pause; use "resume" to continue
kubectl delete cronworkflow fraud-retraining -n argo
```

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| No `schedules` | Nothing ever starts | Add the list |
| `* 3 * * *` for "at 3:00" | 60 runs instead of one | `0 3 * * *` |
| Forgetting the time zone | Runs at an unexpected hour | Set `timezone` |
| `schedule` instead of `schedules`, or the reverse | The field does not match your version | The list `schedules` needs Argo 3.6 or later. Older versions use one `schedule` |

## In real projects

- **Watch for silence.** A failed run is red and somebody sees it. A schedule that stops working produces no run at all, so there is nothing red. Send an alert when there has been **no success for** longer than you expect.
- **Choose a sensible interval.** Every minute is for demonstration. Once a day or once a week is more usual, or start a retraining when the monitoring finds drift.
- **Retrained does not mean released.** New data can be broken, and then the new model is worse. Put a gate like the one on [Day 87](../day-87-argo-quality-gate/) between training and registering.
- **Avoid exactly midnight.** Everybody chooses `0 0 * * *`, so all jobs compete at the same minute. `17 2 * * *` works as well.

## Check your understanding

<details>
<summary>1. Write a schedule for every Sunday at 04:30.</summary>

`30 4 * * 0`
</details>

<details>
<summary>2. A run starts every minute and takes 90 seconds. With <code>Forbid</code>, how often does a run really start?</summary>

About every two minutes. Each second tick finds the last run still busy and is skipped.
</details>

<details>
<summary>3. The list of workflows shows no red runs this week. Is retraining healthy?</summary>

Not necessarily. Perhaps there were no runs. Check when the last successful run was.
</details>

## Exercises

1. Change the script to `sleep 90` and watch the start times with `Forbid`. Then try `Allow` and compare.
2. Add a second schedule to the list, so that the workflow runs both every Monday and on the first day of each month.
3. Make the script fail. How many failed runs are kept after five minutes?

## Summary

A CronWorkflow is a schedule plus a normal workflow. The policy `Forbid` skips a run if the last one is still busy. Check not only that runs succeed, but that they happen at all.

**Next:** [Day 91](../day-91-argo-mlflow-pipeline/) puts everything together, and three things are broken.
