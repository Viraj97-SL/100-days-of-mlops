# Day 24: Enable MLflow Autologging

**Time:** 25 minutes · **Tools:** MLflow, scikit-learn

## What you will learn

- What autologging is and how it can work without log calls
- Why default settings matter as much as the ones you type
- What autologging does not know
- Why a training score can be perfect while the model is poor

## The problem

After Day 21, every training script on your team contains ten lines of `log_param` and `log_metric`. People forget them. Last month a model gave surprisingly good results, and now nobody can repeat it. The script logged `C` and `max_iter`, but not the `solver`, because nobody had thought of it. It was a default. Then the library was updated.

You want every training run to record **all** its settings, the scores and the model, without anyone having to remember.

You are done when a run in the experiment `autolog-demo` lists settings that the script never mentions.

## Theory

### Settings you did not choose

When you create a model, you name a few settings:

```python
LogisticRegression(C=1.0, max_iter=200)
```

The model has more than a dozen. All the others get a **default**, a value chosen by the authors of the library. The full recipe is your two settings plus all the defaults.

Defaults are not fixed for ever. A new version of a library may choose another one, and then the same script trains a different model. If the defaults were never written down, you cannot see what changed.

### How autologging works

**Autologging** means that MLflow records a training run by itself. You add one line, before training:

```python
mlflow.autolog()
```

MLflow then replaces the library's `fit` method with its own version. `fit` is the method that trains a scikit-learn model. The new version does the original work and some recording around it:

```mermaid
flowchart LR
  A["your code calls fit()"] --> B["start a run"] --> C["log all settings"] --> D["real training"] --> E["log scores and model"]
```

Replacing a function while a program runs is called **patching**. Think of a security camera at a door. People walk through as before, and the camera notes who passed.

A camera sees only what happens after it is switched on. If you call `autolog()` after `fit()`, there is no run and no error message.

### Manual or automatic?

| | Manual logging | Autologging |
|---|---|---|
| Effort | A line for each value | One line |
| Default settings | Only if you think of them | All of them |
| Test scores | Whatever you calculate | Mostly training scores |
| Business facts, data version | You add them | It cannot know them |
| Works with | Anything | Libraries that MLflow supports |

They are not rivals. Good scripts use both.

### Training scores flatter

Autologging records scores such as `training_f1_score`. The first word is a warning. They are measured on the **same data the model learned from**.

Imagine a student who gets the exam questions the evening before. A perfect mark shows a good memory, not understanding. To find out what the student understands, you ask new questions. In machine learning the new questions are the **test data**, which the model never sees during training. A model that is excellent on training data and weak on test data is **overfitted**.

## Step by step

Your [Day 20 server](../day-20-mlflow-server/) must be running, and [`MLFLOW_TRACKING_URI`](../README.md#every-time-you-open-a-new-terminal) must be set.

### 1. Read the script

[`solution/autolog_experiment.py`](solution/autolog_experiment.py) has only a few lines that matter:

```python
mlflow.set_experiment("autolog-demo")
mlflow.autolog()  # must come before fit()

X = np.array([[0.0], [1.0], [2.0], [3.0]])
y = np.array([0, 0, 1, 1])
LogisticRegression(C=1.0, max_iter=200).fit(X, y)
```

There is no `start_run` and no log call. `X` holds four examples with one number each, and `y` holds the right answers.

### 2. Run it

```bash
python "$REPO/03-mlflow/day-24-autologging/solution/autolog_experiment.py"
```

Among the output you should find:

```text
INFO mlflow.tracking.fluent: Autologging successfully enabled for sklearn.
INFO mlflow.utils.autologging_utils: Created MLflow autologging run with ID '2d4fac07a19d44ecabd0d27ac95ade51', which will track hyperparameters, performance metrics, model artifacts, and lineage information for the current sklearn workflow
```

**Hyperparameter** is the machine learning word for a setting you choose before training.

### 3. See what it recorded

Save this as `inspect_run.py`:

```python
import mlflow

run = mlflow.search_runs(experiment_names=["autolog-demo"]).iloc[0]
for name in sorted(run.index):
    if name.startswith(("params.", "metrics.")):
        print(name, "=", run[name])
```

`.iloc[0]` takes the first row, which is the newest run.

```bash
python inspect_run.py
```

Part of what I got with scikit-learn 1.10:

```text
metrics.training_accuracy_score = 1.0
metrics.training_f1_score = 1.0
params.C = 1.0
params.alpha = 1.0
params.fit_intercept = True
params.max_iter = 200
params.solver = auto
params.tol = 0.0001
```

The script never mentions `solver` or `tol`. The [tests](../../tests/test_mlflow.py) check that both are recorded.

This list also shows why defaults matter. In scikit-learn 1.10, `solver` has the default `auto`, and a new setting, `alpha`, is taking over from `C`. In many earlier versions the default solver was called `lbfgs`. Your list may differ from mine, and now you can see that it does.

### 4. Add an honest score

Now train on the practice data, with a model that is good at memorising. Save this as `overfit.py`:

```python
import mlflow
import pandas as pd
from sklearn.metrics import f1_score
from sklearn.neighbors import KNeighborsClassifier

FEATURES = ["amount", "hour", "num_tx_past_day"]
train, test = pd.read_csv("data/train.csv"), pd.read_csv("data/test.csv")

mlflow.set_experiment("autolog-demo")
mlflow.sklearn.autolog(log_models=False)

with mlflow.start_run(run_name="memoriser"):
    model = KNeighborsClassifier(n_neighbors=1)
    model.fit(train[FEATURES], train["is_fraud"])
    score = f1_score(test["is_fraud"], model.predict(test[FEATURES]))
    mlflow.log_metric("test_f1_score", score)
```

- `KNeighborsClassifier(n_neighbors=1)` finds the most similar past payment and copies its answer. For a payment it has already seen, that is always itself.
- `mlflow.sklearn.autolog` switches on autologging for scikit-learn only. `log_models=False` records settings and scores but does not save the model.
- Because you opened a run yourself, autologging uses it instead of creating one. Your own metric lands in the same run.

```bash
python overfit.py
python inspect_run.py
```

| Metric | Value |
|---|---|
| `training_f1_score` | 1.0 |
| `test_f1_score` | 0.61 |

Autologging alone would have told you that this model is perfect.

## Break it on purpose

In a copy of the solution, move `mlflow.autolog()` to the last line. Run it, then count the runs in `autolog-demo`. When I tried it, there was no error and no new run.

## Common mistakes

| Mistake | Result | Fix |
|---|---|---|
| `autolog()` after `fit()` | No run and no error | Put it at the top, after the imports |
| Reporting `training_f1_score` as the result | You promise more than the model can do | Log a test score |
| Saving every model during a large search | Storage fills up | `log_models=False` |
| Expecting it to work with any library | Nothing is recorded | Check the MLflow documentation for supported libraries |

## In real projects

- **Use autologging for completeness and manual logging for meaning.** Add the data version, the reason for the run, and your test scores yourself.
- **Compare defaults after every library update.** The recorded parameters of two runs show you exactly what changed.
- **Turn off model saving in large searches.** Save the winner only.
- **Check for personal data.** The option `log_input_examples=True` stores rows of your training data with the model. Leave it off when the data is about real people.

## Check your understanding

<details>
<summary>1. You set two parameters, but the run lists more than ten. Where do the others come from?</summary>

They are the library's defaults. Autologging reads every setting from the model, including the ones you did not type.
</details>

<details>
<summary>2. A run shows <code>training_accuracy_score = 1.0</code>. Should you be pleased?</summary>

Not yet. It says that the model gets its own training data right. You need a score on data it has not seen.
</details>

<details>
<summary>3. Can autologging tell you which version of the dataset was used?</summary>

It cannot know a version number that you keep somewhere else, such as a DVC tag. Log it yourself.
</details>

## Exercises

1. Change `n_neighbors` to 15 in `overfit.py`. What happens to the training score and to the test score?
2. Add `mlflow.set_tag("data-version", "practice-v1")` to the run.
3. Replace the model with `DecisionTreeClassifier()` and list the parameters it records. How many had you never heard of?

## Summary

Autologging patches `fit` so that every training records itself, including the default settings that nobody types. Switch it on before training. It measures mostly on training data and knows nothing about your data version or purpose, so add an honest test score and that information yourself.

**Next:** [Day 25](../day-25-model-registry/) gives the best model a name and a version.
