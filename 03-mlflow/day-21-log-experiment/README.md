# Day 21: Log an ML Experiment to MLflow

**Time:** 30 minutes · **Tools:** MLflow, scikit-learn

## What you will learn

- What a run, a parameter, a metric, a tag and an artifact are
- How to record a training run from Python
- Why the name in quotes and the variable beside it are two different things
- What a crash in the middle of a run leaves behind

## The problem

A data scientist on your team has a training script. It works: it sets some options, trains a model and calculates two scores. Then it ends, and everything is gone except a line of text on the screen.

The team needs a **baseline**: a first result that every later model is compared with. A baseline is useful only if it is written down.

Your job is to add the recording. When the script has run, the MLflow page must show one run with:

- three parameters: `n_estimators`, `max_depth`, `random_state`
- two metrics: `accuracy` and `f1_score`
- the model itself

## Theory

### A run

A **run** is one execution of your training code. Train three times and you have three runs. MLflow gives each run a long ID and, unless you choose a name, a random friendly one such as `flawless-wren-91`.

Each run belongs to an **experiment**, which is a group of runs that you want to compare. If you do not choose one, it goes into `Default`. [Day 22](../day-22-organize-experiments/) covers experiments.

### What a run contains

| Word | Question it answers | Example | Type |
|---|---|---|---|
| **Parameter** | What did I choose before training? | `max_depth = 5` | Text |
| **Metric** | How good was the result? | `f1_score = 0.89` | Number |
| **Tag** | What else should people know? | `team = ml-platform` | Text |
| **Artifact** | Which files came out? | The trained model | File |

Compare it with baking. The parameters are the recipe: 180 degrees, 40 minutes. The metric is the score the judges give. The artifact is the cake.

There are two practical differences between parameters and metrics:

- A parameter is stored as text and is fixed once logged. Logging the same parameter again with another value is an error.
- A metric is a number, and you can log it many times in one run, for example once after each round of training. MLflow keeps the history and draws a chart.

### The two metrics in this lesson

**Accuracy** is the share of answers that were right. For fraud it can fool you. If 1 payment in 100 is fraud, a model that always says "not fraud" is 99% accurate and useless.

**F1** looks only at the fraud cases. It combines two questions: "of the payments I flagged, how many were fraud?" (**precision**) and "of the real frauds, how many did I find?" (**recall**). It is high only when both are high. 1.0 is perfect.

### How the calls work

```python
with mlflow.start_run():
    mlflow.log_metric("f1_score", f1)
```

`start_run()` tells the server "a new run begins", and the server returns an ID. Every `log_...` call inside the block sends its data straight away and attaches it to that ID.

`with` is Python's way to guarantee an ending. When the block ends, MLflow marks the run as `FINISHED`. If the block ends with an error, it marks the run as `FAILED`.

"Straight away" is important. Nothing waits until the end, so if line three crashes, what lines one and two logged is already on the server.

### A label is not a variable

Look at `mlflow.log_metric("f1_score", f1)` once more.

- `"f1_score"` is in quotes. It is a **label**: text that MLflow will show as a column name. You can choose any label.
- `f1` has no quotes. It is a **variable**. Python looks up its value, and it must exist.

They may be the same word, and they often are, but nothing connects them.

## Step by step

Your server from [Day 20](../day-20-mlflow-server/) must be running, and [`MLFLOW_TRACKING_URI`](../README.md#every-time-you-open-a-new-terminal) must be set.

### 1. Read the training part

```python
params = {"n_estimators": 100, "max_depth": 5, "random_state": 42}
model = DummyClassifier(strategy="most_frequent").fit(np.array([[0.0], [1.0]]), [0, 1])

accuracy = 0.92
f1 = 0.89
```

A `DummyClassifier` is a stand-in model that learns nothing and always gives the most common answer. The scores are fixed example numbers, not measurements. That is fine here, because today is about recording, not about training.

### 2. Start a run and log the inputs

```python
with mlflow.start_run():
    mlflow.log_params(params)
```

`log_params` (with an s) takes a dictionary and logs every pair. `log_param` logs one.

### 3. Log the results

```python
    mlflow.log_metric("accuracy", accuracy)
    mlflow.log_metric("f1_score", f1)
```

### 4. Save the model

```python
    mlflow.sklearn.log_model(model, name="model")
```

`mlflow.sklearn` knows how to save scikit-learn models. It stores more than the model: it also writes down which library versions are needed to load it.

The full file is [`solution/log_experiment.py`](solution/log_experiment.py).

### 5. Run it

```bash
python "$REPO/03-mlflow/day-21-log-experiment/solution/log_experiment.py"
```

```text
🏃 View run flawless-wren-91 at: http://localhost:5000/#/experiments/0/runs/526ab78632504468b58dc633ef4bc5ab
🧪 View experiment at: http://localhost:5000/#/experiments/0
```

Open the first link. You should see three parameters, two metrics and a model.

### 6. Look at the files

```bash
find mlflow-artifacts -type f
```

You will find a folder whose name starts with `m-`, with five files inside:

| File | Purpose |
|---|---|
| `MLmodel` | A description: what kind of model, and how to load it |
| `model.skops` (or `model.pkl`) | The model itself. The format depends on your MLflow version ([Day 26](../day-26-model-signature/)) |
| `requirements.txt`, `python_env.yaml`, `conda.yaml` | The library versions, in three formats |

The [tests](../../tests/test_mlflow.py) check the parameters, both metrics and the model.

## What went wrong for me

I logged the second score like this:

```diff
-mlflow.log_metric("f1_score", f1_score)
+mlflow.log_metric("f1_score", f1)
```

```text
NameError: name 'f1_score' is not defined
```

The script kept the score in a variable called `f1`. I wrote the label twice, as if the variable had the same name. The mistake was in the instructions I followed, and I did not compare them with the script.

The error also taught me something about MLflow. The crash happened **after** the parameters and the accuracy had been sent, so an incomplete run stayed on the server.

## Break it on purpose

Make a copy with my mistake in it, and run it:

```bash
sed 's/"f1_score", f1)/"f1_score", f1_score)/' \
  "$REPO/03-mlflow/day-21-log-experiment/solution/log_experiment.py" > broken.py
python broken.py
```

`sed` replaces text. Now compare the two runs. Save this as `compare.py`:

```python
import mlflow

runs = mlflow.search_runs(experiment_names=["Default"])
columns = ["tags.mlflow.runName", "status", "metrics.accuracy", "metrics.f1_score"]
print(runs[columns])
```

```bash
python compare.py
```

```text
  tags.mlflow.runName    status  metrics.accuracy  metrics.f1_score
0  grandiose-foal-332    FAILED              0.92               NaN
1    flawless-wren-91  FINISHED              0.92              0.89
```

`NaN` means "not a number": the value is missing. The failed run has an accuracy of 0.92 and looks almost normal.

## Common mistakes

| Mistake | Result | Fix |
|---|---|---|
| Using the label as a variable name | `NameError` | Pass the variable that holds the value |
| Logging outside the `with` block | MLflow starts another run by itself, and your data is split over two | Keep every call indented inside the block |
| Logging a score as a parameter | It is stored as text, so you cannot search with `>` | Use `log_metric` for numbers you will compare |
| `f1` in one script, `f1_score` in another | Two separate columns that cannot be compared | Agree on names as a team |

## In real projects

- **Check the status before you use a run.** Filter for `FINISHED`. A crashed run keeps its partial data.
- **Do the risky work first.** Train and calculate all scores, then open the run and log. A crash in training then leaves nothing half-finished. The drawback is that you have no record of the failure.
- **Record what the data was**, for example a DVC version or a file hash. The same settings with other data give another model.
- **Never log passwords.** Everyone with access to the server can read parameters and tags.

## Check your understanding

<details>
<summary>1. The learning rate you chose is 0.01. Is it a parameter or a metric?</summary>

A parameter. You chose it before training. A metric is something you measure afterwards.
</details>

<details>
<summary>2. Will <code>mlflow.log_metric("banana", f1)</code> work?</summary>

Yes. The label can be any text. You get a column named `banana` with the F1 value, which helps nobody, but MLflow does not mind.
</details>

<details>
<summary>3. Your script crashes at <code>log_model</code>. What does the server show?</summary>

A run with the status `FAILED` that has parameters and metrics but no usable model.
</details>

## Exercises

1. Give the run a name with `mlflow.start_run(run_name="baseline")`, and add a tag with `mlflow.set_tag("owner", "me")`.
2. Log a metric called `loss` five times in a loop with `mlflow.log_metric("loss", value, step=i)`. Look at the chart in the browser.
3. Log the parameter `max_depth` twice with different values. Read the error.

## Summary

A run is one training, recorded. Parameters are what you chose, metrics are what you measured, and artifacts are the files that came out. Each call sends its data at once, so a crash leaves a `FAILED` run behind. The label in quotes and the variable beside it are independent.

**Next:** [Day 22](../day-22-organize-experiments/) gives each project its own place.
