# Day 40: Fix and Complete a Five-Stage Training Capstone

**Time:** 75 minutes · **Tools:** GNU Make, Optuna, MLflow

## What you will learn

- How to connect stages with Make, so that one command runs everything
- Why a failing stage must stop the ones after it
- What a release threshold is, and how to check it safely
- The difference between failing open and failing closed

## The problem

Your team wants to retrain the fraud model with a single command:

```bash
make train-pipeline
```

It should check the data, try several models, choose the best, refuse it if it is not good enough, register it for the test environment, and write a report for the release manager.

All five scripts exist, but the command fails. You fix the error, run it again, and get a different one. Then the errors stop, and the report is empty.

You are done when the command finishes without an error, and:

1. `reports/training_report.json` shows the check result, the best model, its settings, its F1 score and the number of trials
2. The model registry holds a new version of `fraud-detector` with the alias `staging`

## Theory

### Five stages, one chain

```mermaid
flowchart LR
  V["validate"] --> T["tune"] --> S["select"] --> R["register"] --> P["report"]
```

| Stage | Question | Writes |
|---|---|---|
| Validate | Is the data usable? | `validation_status.json` |
| Tune | Which settings work? ([Day 35](../day-35-optuna-tuning/)) | Runs in MLflow |
| Select | Which run is best, and is it good enough? ([Day 36](../day-36-model-bakeoff/)) | `selection.json` |
| Register | How will others find this model? ([Day 25](../../03-mlflow/day-25-model-registry/)) | A version in the registry |
| Report | What happened? | `training_report.json` |

Running these in a fixed order, and dealing with failures, is called **orchestration**.

### What Make gives you

Make is a program that runs commands listed in a `Makefile` ([Day 5](../../01-foundations/day-05-makefile/)):

```makefile
.PHONY: train-pipeline clean

train-pipeline:
	python3 src/validate_data.py
	python3 src/tune.py
```

- `train-pipeline` is a **target**, the name you type after `make`. The indented lines are its commands. They must start with a **tab**. With spaces, Make says `missing separator`.
- `.PHONY` says that the name is a command, not a file.
- Make runs the lines from top to bottom, and **stops at the first command whose exit code is not 0**.

The last point makes a chain safe. If the data check fails, nothing trains on bad data. But Make knows nothing about your work. It cannot see that "select" needs the results of "tune". The order is your job.

### Errors come in layers

A pipeline shows you only its first failure. The later stages never ran, so their mistakes are still hidden. When you fix one error and see a new one, that is progress. Expect it.

The dangerous mistakes are at the bottom: the ones that produce no error at all. You find them only by comparing the **result** with the requirements ([Day 37](../day-37-pipeline-wiring/)).

### The release threshold

Choosing the best of ten models does not mean that it is good. The best of ten bad models is still bad. A **release threshold** is a minimum: below it, nothing gets released, and the pipeline stops.

A threshold belongs to **one** score. "At least 0.4" was decided for F1. Accuracy is usually much higher when fraud is rare ([Day 33](../day-33-evaluation-report/)), so comparing accuracy with an F1 limit opens the gate for almost anything.

There is a small trap in how you write the check. A broken calculation can give **NaN** ("not a number"). Every comparison with NaN is false:

| Check | With NaN | Result |
|---|---|---|
| `if score < 0.4: stop` | false | The broken model **passes** |
| `if not score >= 0.4: stop` | true | The broken model is stopped |

For normal numbers, the two lines do the same thing.

### Fail open, fail closed

What should a gate do when it does not know the answer?

- **Fail open**: when in doubt, let it through. A fire exit should fail open: if the power goes out, the door must unlock.
- **Fail closed**: when in doubt, stop. A bank vault should fail closed.

A model release is like the vault. If the check result is missing, the answer is not "ok". It is "we do not know", and that means stop. In Python, the difference can be one word:

```python
validation.get("status", "ok")   # missing? then say "ok"  (fails open)
validation["status"]             # missing? then crash     (fails closed)
```

### Registry and alias

The **model registry** is a catalogue of models. Each time you register `fraud-detector`, it gets the next version number. An **alias** is a movable label, such as `staging`, that points at one version. The test environment always loads "the version called staging", so moving the label delivers a new model without changing any code.

## Step by step

### 1. Prepare a separate folder

This project has a `clean` command that deletes folders, so give it its own place:

```bash
source ~/training-practice/env/bin/activate      # from "Set up once"
export REPO=~/100-days-of-mlops
export MLFLOW_TRACKING_URI=sqlite:///mlflow.db
cp -r $REPO/04-training/day-40-training-capstone/start ~/training-capstone
cd ~/training-capstone
python $REPO/practice/make_data.py .
```

If you have not made the environment yet, see [Set up once](../README.md#set-up-once).

The [`start/`](start/) folder is my own practice version. It has the same four faults that I met in the lab. `validate_data.py` and `tune.py` are correct. I wrote them as replacements, because the originals belong to the lab.

### 2. First error: the order

```bash
make train-pipeline
```

```text
[validate] ok, 200 rows
[select] no runs found. Run the tune stage first.
make: *** [Makefile:5: train-pipeline] Error 1
```

The Makefile tried to choose a model before any had been trained. The message tells you what to do. Move `tune.py` above `select_model.py`:

```diff
 	python3 src/validate_data.py
-	python3 src/select_model.py
 	python3 src/tune.py
+	python3 src/select_model.py
 	python3 src/register.py
```

### 3. Now it "works". Look at the results

```bash
make train-pipeline
cat reports/training_report.json reports/selection.json
```

This takes a minute or so. It ends without an error, but the report is `{}`: an empty dictionary. And `selection.json` says this:

```text
  "f1_score": 0.92
```

Compare it with the line that the tune stage printed: `best f1 0.867`. Three faults are left, and none of them stopped the pipeline.

### 4. The wrong score

In `select_model.py`, the runs were sorted by F1, but the next line read a different column:

```diff
-score = float(best["metrics.accuracy"])
+score = float(best["metrics.f1_score"])
```

So 0.92 was the **accuracy**, stored under the name `f1_score` and compared with a limit made for F1. Here, both numbers are above 0.4, so nothing happened. The lines that follow are the gate:

```python
if not score >= RELEASE_THRESHOLD:  # also rejects NaN
    raise SystemExit(f"[select] best F1 {score:.4f} is below {RELEASE_THRESHOLD}")
```

`SystemExit` with a text prints it and ends with exit code 1, so Make stops too.

### 5. The missing alias

`register.py` created a version, but nothing pointed at it. Anyone who asked for `staging` would find nothing.

```python
version = mlflow.register_model(f"runs:/{selection['run_id']}/model", MODEL)
MlflowClient().set_registered_model_alias(MODEL, RELEASE_ALIAS, version.version)
```

`register_model` returns an object that describes the new version. Its number is in the attribute `.version`, hence `version.version`.

### 6. The empty report

`report.py` has to collect what the other stages wrote:

```python
report = {
    # No default: a missing status must fail, not read as "ok".
    "validation_status": validation["status"],
    "best_model": selection["model_type"],
    "best_params": mlflow.get_run(selection["run_id"]).data.params,
    "metrics": {"f1_score": selection["f1_score"]},
    "total_trials": len(trials),
}
```

The settings of the winner are not in `selection.json`, but the run ID is. With it, `mlflow.get_run` finds the rest. This is why a run ID belongs in every report.

The complete files are in [`solution/`](solution/): [`Makefile`](solution/Makefile), [`select_model.py`](solution/src/select_model.py), [`register.py`](solution/src/register.py) and [`report.py`](solution/src/report.py).

### 7. Run it all again, and check the result

```bash
make train-pipeline
cat reports/training_report.json
python -c "
from mlflow import MlflowClient
print(MlflowClient().get_registered_model('fraud-detector').aliases)"
```

My report, from a run in a fresh folder:

```json
{
  "validation_status": "ok",
  "best_model": "random_forest",
  "best_params": {
    "n_estimators": "43",
    "max_depth": "3"
  },
  "metrics": {
    "f1_score": 0.8666666666666667
  },
  "total_trials": 10
}
```

Your `total_trials` will be 20 if this is your second full run, because the ten earlier trials are still in MLflow. The version number grows too. The alias must point at the newest version, for example `{'staging': 2}`.

## What went wrong for me

**A wrong variable name.** In `register.py` I wrote `model_version.version`, copied from an example. In this script, the variable was called `version`. Pasted code brings its own names with it.

**A report that destroyed itself.** I pasted example code into the middle of `report.py`. It built a report and saved it. But the original line, `report = {}`, came **after** it, followed by the original code that saves the file. So even a correct report would have been **overwritten with an empty one**, with no error.

Reading that code again now, I see a third fault. It asked `selection.json` for `params` and `total_trials`, which the select stage never wrote. That would have been a `KeyError`. So the loud mistake stood in front of the silent one.

When I paste code now, I read the function from top to bottom afterwards, and look for the **last** place that writes the file.

## Break it on purpose

Remove the data check's answer, and try to write a report:

```bash
echo '{}' > reports/validation_status.json
python src/report.py; echo "exit code: $?"
```

```text
KeyError: 'status'
exit code: 1
```

Now change `validation["status"]` to `validation.get("status", "ok")` and run it again. The exit code is 0, and the report says `"validation_status": "ok"` about a check that has no result. An earlier version of my own report did this. The [tests](../../tests/test_training.py) now cover it, together with the whole `make` chain.

## Common mistakes

| Mistake | Result |
|---|---|
| Stopping when the errors stop | The silent faults go to production |
| A default such as `"ok"` for a missing result | The report approves something nobody checked |
| Spaces instead of a tab in the Makefile | `missing separator` |
| Reading one score and labelling it as another | The gate checks the wrong thing |

## In real projects

- **Old trials can win again.** Trials from earlier runs are still in the experiment, so last week's model may be chosen today. Tag each pipeline run with an ID and filter on it.
- **Compare with the current model, not only with a fixed limit.** A new model with 0.45 passes a limit of 0.4, but it should not replace one that scores 0.80.
- **Do not release straight to customers.** This pipeline sets `staging` only. Moving to production should be a separate step, with its own checks.
- **Make is a good start, not the end.** It has no schedule, no retries and no history. Tools for that come in [Module 10](../../10-orchestration-k8s/).

## Check your understanding

<details>
<summary>1. The validate stage finds a problem and prints a warning, but exits with code 0. What does Make do?</summary>

It continues, and trains on the bad data. Make reads only the exit code, not the text.
</details>

<details>
<summary>2. Should a check for stolen cards fail open or closed if its database is unreachable?</summary>

There is no single right answer. Closed is safer, but blocks every customer. Open keeps the shop running, but lets fraud through. The important thing is that somebody decides on purpose. For releasing a model there is no hurry, so closed is right.
</details>

<details>
<summary>3. Why is an empty report worse than a crash?</summary>

A crash is noticed and repaired. An empty report looks like a finished job, and somebody may release a model because "the pipeline was green".
</details>

## Exercises

1. Write a small script, `src/check_report.py`, that stops with an error if a key is missing or the report is empty. Add it as the last stage.
2. Put a single space into one `amount` in `data/train.csv`. In my test, `validate_data.py` said "ok", and the tune stage crashed with `could not convert string to float`. Improve the validation so that it catches this.
3. Tag every trial with a pipeline ID, and make `select_model.py` and `report.py` use only the trials of the current run. `total_trials` should then stay at 10.

## Summary

One command can now check, train, choose, register and report. Make stops at the first failure, but the order, the right score and the honest default are up to you. Fix the loud errors first, then compare the result with the goal, because the most dangerous faults make no sound.

You have finished the training module. You can train, measure, compare, speed up and automate a model, and you know where silent errors like to hide.

**Next:** [Day 41](../../05-features-secrets-data-quality/day-41-feast-training-set/) asks where good features come from.
