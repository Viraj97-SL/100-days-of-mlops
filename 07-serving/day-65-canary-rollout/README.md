# Day 65: Simulate a Canary Rollout for Model Updates

**Goal:** release a new model in steps, and go back automatically if it fails.
**Tools:** Python

## Fix

| Phase | v1 | v2 |
|---|---|---|
| 1 | 95% | 5% |
| 2 | 70% | 30% |
| 3 | 0% | 100% |

The rollout stops if more than 5% of v2's requests fail. The starter code had this limit at 100%, so it could never stop.

Full file: [`solution/canary_deploy.py`](solution/canary_deploy.py)

## Verify

```bash
python canary_deploy.py      # OUTCOME: PROMOTED
```

## Lesson

**One successful run proves very little.** The lab uses one fixed random seed. I ran the same rollout 2,000 times with different seeds:

| Real error rate of v2 | Requests per phase | Promoted |
|---|---|---|
| 2% (healthy) | 100 | 78% |
| 2% (healthy) | 1,000 | 92% |
| 2% (healthy) | 3,000 | 99% |
| 10% (broken) | 100 | 1% |

With 100 requests per phase, **about one healthy release in five is cancelled by chance**. In phase 1, v2 gets only about five requests, so a single error looks like 20%.

A canary needs enough traffic at each step, not just the right percentages. The [tests](../../tests/test_serving.py) keep these results on record.

## Production notes

*Added afterwards; not part of the lab.*

- Set a minimum number of requests before deciding.
- Compare v2 with v1 at the same time. If both have errors, the cause is probably elsewhere.
- Errors are not the only risk. A model can answer every request and be wrong, so watch the share of payments flagged as well.
- The next step is a tool such as Argo Rollouts or Flagger, which does this with real traffic.
