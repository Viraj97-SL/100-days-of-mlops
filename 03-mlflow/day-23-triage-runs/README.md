# Day 23: Search, Compare, and Triage MLflow Runs

**Time:** 30 minutes · **Tools:** MLflow

## What you will learn

- How to sort and filter runs, in the browser and in code
- The filter language, and its three most common surprises
- Why mistakes hide at the edges of a rule
- Why you label weak runs instead of deleting them

## The problem

A colleague tried ten versions of the fraud model. All ten runs are in the `fraud-detection` experiment, and your colleague has gone on holiday. The team must decide today which one goes to the next review.

Nobody wants to discuss ten models. You need to **triage** them, a word from hospitals: sort quickly into groups, so that attention goes to the right place. The team agreed on these rules, using the F1 score:

| Runs | `review-status` tag |
|---|---|
| The one run with the highest F1, if it is above 0.85 | `shortlisted` |
| Every run with an F1 below 0.75 | `rejected` |
| Everything else, including second place | No tag |

## Theory

### Searching is what the database is for

On [Day 20](../day-20-mlflow-server/) you saw that MLflow keeps small records in a database. Searching them is the reward. A search has four parts:

| Part | Question | Example |
|---|---|---|
| Experiment IDs | Where do I look? | `["1"]` |
| Filter | Which runs do I want? | `metrics.f1_score > 0.85` |
| Order | Which come first? | `metrics.f1_score DESC` |
| Limit | How many? | `max_results=1` |

`DESC` means descending: largest first. `ASC` means ascending: smallest first.

"The best run" is therefore a search with a filter, an order and a limit of one.

### The filter language

A filter is a line of text. It looks like the `WHERE` part of the database language SQL, but it is smaller.

| What | How to write it |
|---|---|
| A metric | `metrics.f1_score > 0.85` |
| A parameter | `params.max_depth = '5'` |
| A tag | `tags.team = 'ml-platform'` |
| Something about the run itself | `attributes.status = 'FINISHED'` |
| A name with a hyphen | ``tags.`review-status` = 'rejected'`` |
| Two conditions | `metrics.f1_score > 0.8 AND params.max_depth = '5'` |

Three things surprise almost everyone:

1. **Parameters are text.** You need quotes, and you cannot use `>` with them. Only metrics are numbers.
2. **There is no `OR`.** Run two searches instead.
3. **A misspelled metric is not an error.** `metrics.f1 > 0.8` returns an empty list if no run has a metric called `f1`. An empty result can mean "no good runs" or "wrong name".

### Rules have edges

Read the rules again. Is a run with exactly 0.75 rejected? "Below 0.75" means **smaller than** 0.75, so no. What about 0.88, when the best run has 0.91? It is above 0.85, but it is second, so it gets nothing.

Most bugs in rules like these sit exactly on a boundary:

| F1 | `< 0.75` | `<= 0.75` |
|---|---|---|
| 0.74 | rejected | rejected |
| **0.75** | **not rejected** | **rejected** |
| 0.76 | not rejected | not rejected |

One extra `=` changes somebody's result, and nothing crashes. So whenever you write a rule with a limit, test three values: just below, exactly on it, and just above.

### Tag, do not delete

A weak run still carries information: "we tried depth 12 and it was worse". Delete it, and someone will try depth 12 again next month. A tag keeps the knowledge and removes the noise, because you can filter by it.

## Step by step

Your [Day 20 server](../day-20-mlflow-server/) must be running, and [`MLFLOW_TRACKING_URI`](../README.md#every-time-you-open-a-new-terminal) must be set.

### 1. Create ten runs to work with

```bash
python "$REPO/03-mlflow/day-23-triage-runs/start/seed_runs.py"
```

[`start/seed_runs.py`](start/seed_runs.py) creates `candidate-01` to `candidate-10`. The scores are made up, and two of them sit exactly on a boundary on purpose.

### 2. Do it by hand once

I did this lab in the browser, and it is worth doing once to understand the task:

1. Open the `fraud-detection` experiment.
2. If you do not see `f1_score`, use the **Columns** button to show it.
3. Click the column title to sort.
4. Open a run and add the tag `review-status`.

Stop after one or two. Ten runs are boring. A hundred are impossible.

### 3. Find the best run in code

The full script is [`solution/triage_runs.py`](solution/triage_runs.py). It begins by finding the experiment ID, as on Day 22. Then:

```python
best = client.search_runs(
    ids,
    "metrics.f1_score > 0.85",
    order_by=["metrics.f1_score DESC"],
    max_results=1,
)
```

The filter makes sure that a poor winner is not shortlisted. If the best of ten bad runs has 0.60, the list is empty and nothing is tagged. The order puts the best first, and the limit drops second place.

### 4. Find the weak runs

```python
weak = client.search_runs(ids, "metrics.f1_score < 0.75")
```

This needs no order, because all of them get the same tag.

### 5. Write the tags

```python
for run in best:
    client.set_tag(run.info.run_id, TAG, "shortlisted")
```

`best` is a list with one run or none. A loop handles both without an extra check.

### 6. Run it and check

```bash
python "$REPO/03-mlflow/day-23-triage-runs/solution/triage_runs.py"
```

```text
shortlisted 1, rejected 3
```

Never trust only the summary line. Save this as `show.py`:

```python
import mlflow

runs = mlflow.search_runs(
    experiment_names=["fraud-detection"], order_by=["metrics.f1_score DESC"]
)
print(runs[["tags.mlflow.runName", "metrics.f1_score", "tags.review-status"]])
```

```bash
python show.py
```

```text
  tags.mlflow.runName  metrics.f1_score tags.review-status
0        candidate-07              0.91        shortlisted
1        candidate-03              0.88                NaN
2        candidate-08              0.85                NaN
3        candidate-01              0.82                NaN
4        candidate-10              0.80                NaN
5        candidate-06              0.79                NaN
6        candidate-04              0.75                NaN
7        candidate-02              0.71           rejected
8        candidate-05              0.64           rejected
9        candidate-09              0.58           rejected
```

`mlflow.search_runs` returns a pandas table, which is handy for reading. `client.search_runs` returns a list of run objects, which is handy for changing them. `NaN` here means "no tag". Second place and the 0.75 run are both untagged, as the rules say. The [tests](../../tests/test_mlflow.py) check the same two cases.

## Break it on purpose

The script has a weakness, and it is a silent one. Next week a better model arrives. Save this as `newcomer.py`:

```python
import mlflow

mlflow.set_experiment("fraud-detection")
with mlflow.start_run(run_name="candidate-11"):
    mlflow.log_metric("f1_score", 0.93)
```

```bash
python newcomer.py
python "$REPO/03-mlflow/day-23-triage-runs/solution/triage_runs.py"
python show.py
```

The script reports `shortlisted 1`, but the table now shows **two** shortlisted runs: 0.93 and 0.91. The script added a tag to the new winner and never removed the old one. Exercise 1 asks you to fix this.

## Common mistakes

| Mistake | Result | Fix |
|---|---|---|
| `params.max_depth = 5` | `Expected a quoted string value` | Write `'5'` |
| `... OR ...` in a filter | `Invalid clause(s) in filter string` | Run two searches |
| A tag name with a hyphen and no backticks | The filter is not understood | ``tags.`review-status` `` |
| A misspelled metric name | An empty result and no error | Check that the search can find at least one run |

## In real projects

- **Clear old tags before you set new ones.** Otherwise a former winner stays shortlisted.
- **Filter on status as well.** A run that crashed after logging one good number can win. Add `AND attributes.status = 'FINISHED'`.
- **One metric is rarely enough.** Look at speed, model size and results for important customer groups too. A model with 0.91 that needs two seconds per payment may be useless.
- **Small differences may be luck.** 0.91 against 0.90 on a small test set says little. [Day 34](../../04-training/day-34-cross-validation/) shows a better comparison.

## Check your understanding

<details>
<summary>1. The best of ten runs has an F1 of 0.85. What does the script shortlist?</summary>

Nothing. The rule says above 0.85, and 0.85 is not above 0.85.
</details>

<details>
<summary>2. Why does <code>params.max_depth > '9'</code> fail?</summary>

Parameters are stored as text, and MLflow does not allow "greater than" on them. As text, "10" would even come before "9".
</details>

<details>
<summary>3. A search for <code>metrics.f1 > 0.8</code> returns nothing. Name two possible reasons.</summary>

No run scored above 0.8, or the metric has another name, such as `f1_score`.
</details>

## Exercises

1. In a copy of the script, remove the `review-status` tag from every run that has one before you tag the winners. Use `client.delete_tag(run_id, key)`.
2. Change `< 0.75` to `<= 0.75` and find the run whose result changes.
3. Print the three best finished runs with their `max_depth`.

## Summary

Triage means sorting runs by agreed rules. A search has a place, a filter, an order and a limit. Parameters are text, there is no `OR`, and a wrong name gives an empty list. Test the edges of every rule, and tag weak runs instead of deleting them.

**Next:** [Day 24](../day-24-autologging/) lets MLflow do the recording by itself.
