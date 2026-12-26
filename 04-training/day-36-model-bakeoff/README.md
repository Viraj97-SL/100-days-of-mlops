# Day 36: Fix a Multi-Model Bake-Off in the MLflow Compare View

**Time:** 45 minutes · **Tools:** MLflow, scikit-learn

## What you will learn

- How three popular kinds of model work, in plain words
- What makes a comparison between models fair
- How to search and sort MLflow runs from Python
- Why a report must answer its reader's first question

## The problem

A **bake-off** is a competition. Your team trains three kinds of fraud model, scores each one, and records the results in MLflow. A script called `bakeoff.py` then reads the results and writes the winner to `reports/winner.json`.

This is what the file says:

```json
{
  "run_id": "e60d8d179b6644ffbefb4748522c1901",
  "f1_score": 0.789792663476874
}
```

Your manager asks: "So which model won?" Nobody in the room can answer.

You are done when `winner.json` contains the kind of model (`model_type`), the `run_id` and the `f1_score`, and when they belong to the run with the highest F1.

## Theory

### Three kinds of model

**Logistic regression** gives each feature a weight, adds everything up, and turns the total into a probability. Think of a form with points: a large amount adds points, a normal hour removes some. More points means more likely fraud. It is small, fast and easy to explain. But each feature pushes in one direction only, so it cannot learn by itself that midnight is risky *and* so is 4 a.m., while noon is not.

**Random forest** trains many decision trees **independently** and lets them vote ([Day 31](../day-31-config-driven/)). Picture a crowd: each person has a slightly different view, and the average is better than most individuals. It works well without much tuning.

**Gradient boosting** also uses many trees, but trains them **one after another**. Each new tree concentrates on what the trees before it still get wrong. Picture a series of proofreaders, each correcting what the last one missed. It is often the strongest on tables of data, but it can memorise noise when there are few rows.

| | Logistic regression | Random forest | Gradient boosting |
|---|---|---|---|
| Built from | One weighted sum | Many independent trees | Trees that correct each other |
| Easy to explain? | Yes | Partly | Partly |
| Needs scaled features? | Usually helps | No | No |
| Main risk | Too simple | Large and slower to use | Memorising noise |

**Scaling** means bringing the features to a similar size. An amount can be 4,000 and an hour at most 23. Trees do not care, because they only ask "above or below?".

No kind is always best. That is the reason for a bake-off.

### What makes it fair?

A race is fair when everyone runs the same distance. For models this means:

- the **same data**, split into the **same folds**
- the **same score**, calculated the same way
- a similar amount of tuning for each candidate

If one model is tested on easier rows, its score says more about the rows than about the model.

### Tags, metrics and parameters in MLflow

| You want to store | Use | Example |
|---|---|---|
| A setting | Parameter | `max_depth = 5` |
| A result | Metric (always a number) | `f1_score = 0.79` |
| A label for people and searches | **Tag** | `candidate = random_forest` |

The kind of model is stored in a tag called `candidate`. The information was in MLflow all along. The report left it out.

### Searching runs from Python

`mlflow.search_runs` returns a table (a pandas DataFrame) with one row for each run. Column names have a prefix: `metrics.f1_score`, `params.max_depth`, `tags.candidate`.

`order_by=["metrics.f1_score DESC"]` sorts the table. `DESC` means descending, from high to low. If you leave the word out, the order is **ascending**, and the first row is the worst model.

## Step by step

### 1. Prepare the folder

See [Set up once](../README.md#set-up-once), then:

```bash
cd ~/training-practice && source env/bin/activate
export REPO=~/100-days-of-mlops
export MLFLOW_TRACKING_URI=sqlite:///mlflow.db
cp $REPO/04-training/day-36-model-bakeoff/start/train_candidates.py .
cp $REPO/04-training/day-36-model-bakeoff/solution/bakeoff.py .
```

The lab had one training script per model. I wrote a short replacement, [`train_candidates.py`](start/train_candidates.py), that trains all three.

### 2. Train the three candidates

These are the parts that matter:

```python
CANDIDATES = {
    "random_forest": RandomForestClassifier(max_depth=5, random_state=42),
    "gradient_boosting": GradientBoostingClassifier(max_depth=3, random_state=42),
    "logistic_regression": make_pipeline(StandardScaler(), LogisticRegression()),
}
cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)
```

One splitter with a fixed seed serves all three, so they sit the same exam. `make_pipeline` joins the scaling and the model, so the scaling is learned inside each fold and nothing leaks ([Day 34](../day-34-cross-validation/)).

```python
with mlflow.start_run(run_name=name, tags={"candidate": name}):
    mlflow.log_metric("f1_score", scores.mean())
```

```bash
python train_candidates.py
```

```text
random_forest        f1 = 0.790 (spread 0.047)
gradient_boosting    f1 = 0.707 (spread 0.077)
logistic_regression  f1 = 0.762 (spread 0.042)
```

### 3. Look at them side by side

Start the MLflow page ([Set up once](../README.md#set-up-once) shows how), open the `bakeoff` experiment, select the three runs and click **Compare**. This view puts their settings and scores next to each other. It is the quickest way to check a report by eye.

### 4. Find the winner

```python
runs = mlflow.search_runs(
    experiment_names=[EXPERIMENT],
    filter_string="attributes.status = 'FINISHED'",
    order_by=["metrics.f1_score DESC"],
    max_results=1,
)
```

- The filter removes runs that crashed or are still going.
- `max_results=1` asks for the top row only. This is safe because the sorting happens first.

```python
if runs.empty:
    raise SystemExit(f"No finished runs in {EXPERIMENT!r}. Run the trainers first.")
```

An empty table would cause a confusing error on the next line. A clear message tells the reader what to do.

### 5. Complete the report

```diff
 report = {
+    "model_type": winner["tags.candidate"],
     "run_id": winner["run_id"],
     "f1_score": float(winner["metrics.f1_score"]),
 }
```

```bash
python bakeoff.py
```

```text
{'model_type': 'random_forest', 'run_id': 'e60d8d17...', 'f1_score': 0.789792663476874}
```

Your run ID will be different. The full file is [`solution/bakeoff.py`](solution/bakeoff.py).

### 6. Question the result

The random forest beat logistic regression by 0.028, but the scores move by about 0.045 from fold to fold. That is not a clear victory. A good report would say: "The random forest is ahead, but logistic regression is close, and much easier to explain."

## A gap in my notes

The task said that the script also chose the **wrong winner**. When I first copied the script into my notes, it already sorted by `metrics.f1_score DESC`, so I may have fixed that part by then. I cannot say what the original mistake was.

What I can show is how it looks if `DESC` is missing. On the practice data:

```text
{'model_type': 'gradient_boosting', ..., 'f1_score': 0.7071750321750322}
```

The last-placed model wins, without an error.

## Break it on purpose

Old results stay in MLflow, and they can win. Add one to the experiment:

```bash
python -c "
import mlflow
mlflow.set_experiment('bakeoff')
with mlflow.start_run(tags={'candidate': 'last_months_experiment'}):
    mlflow.log_metric('f1_score', 0.99)"
python bakeoff.py
```

```text
{'model_type': 'last_months_experiment', ..., 'f1_score': 0.99}
```

The script searches every run ever logged. A result from last month, on easier data, beats today's candidates. To repair it, give each bake-off an ID, store it as a tag, and filter on it. Exercise 1 asks you to do that. Delete the fake run in the MLflow page when you have finished.

## Common mistakes

| Mistake | Result |
|---|---|
| Leaving out `DESC` | The worst model wins |
| Different splits for each candidate | The scores cannot be compared |
| `f1` in one script and `f1_score` in another | Two columns, and some candidates have no score |
| Testing the script with the winner in first place | A script that always takes the first run would pass too |

The [tests](../../tests/test_training.py) avoid the last mistake: they give the highest score to a model that is neither first nor last.

## In real projects

- **Tag each comparison with an ID and filter on it**, so that old runs cannot win.
- **When scores are close, choose the simpler model.** It is easier to explain, cheaper to run and easier to repair.
- **Compare more than one number.** Speed, size and the time to retrain also matter when a payment must be checked in milliseconds.
- **Write reports for people.** A run ID is precise, and you need it to find the run. But it means nothing to a reader.

## Check your understanding

<details>
<summary>1. What is the main difference between a random forest and gradient boosting?</summary>

A forest trains its trees independently and combines their votes. Boosting trains them in order, and each new tree tries to correct the remaining mistakes.
</details>

<details>
<summary>2. Why is the kind of model stored as a tag and not as a metric?</summary>

A metric must be a number. "random_forest" is a label, and tags are made for labels that you search and filter by.
</details>

<details>
<summary>3. Model A scored 0.81 on Monday's data. Model B scored 0.79 on Tuesday's data. Who won?</summary>

Nobody. They took different exams. Test both on the same data.
</details>

## Exercises

1. Make `train_candidates.py` read a bake-off ID from the command line and store it as a tag. Then filter on it in `bakeoff.py` with `tags.bakeoff_id = '...'`. Check that the 0.99 run can no longer win.
2. Add the names and scores of the losing models to `winner.json`. Would your manager's next question now be easier to answer?
3. Remove the `StandardScaler`. Does the logistic regression score change?

## Summary

A fair bake-off uses the same data, the same folds and the same score for every candidate. Sort in the right direction, keep old runs out, and write a report that answers the obvious question: which model won, and by how much?

**Next:** [Day 37](../day-37-pipeline-wiring/) finds a pipeline that ignores its own work.
