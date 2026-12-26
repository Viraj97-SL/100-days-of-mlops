# Day 25: Register, Version, and Manage Model Lifecycle

**Time:** 35 minutes · **Tools:** MLflow Model Registry

## What you will learn

- What a model registry adds to a list of runs
- How versions and aliases work, and why they are separate
- Why aliases replaced the older "stages"
- How to release a model, and undo the release, without changing code

## The problem

You have two trained fraud models: a `baseline` and an `improved` one. The operations team runs the live system, and they ask three questions:

1. Which model is live right now?
2. If the new one misbehaves at 3 a.m., how do we go back?
3. Do we have to change our code each time you train a better one?

At the moment the honest answers are "ask the data scientist", "find the old file" and "yes". You need a system that answers all three. In the lab, this was the target:

| Version | Run | F1 | Alias |
|---|---|---|---|
| 1 | `baseline` | 0.80 | `challenger` |
| 2 | `improved` | 0.89 | `champion` |

## Theory

### From runs to a registry

An experiment is a workshop. It is full of attempts, and most of them are never used. A **model registry** is the shop window: a short, tidy list of the models that matter.

```mermaid
flowchart LR
  R1["Run: baseline"] --> V1["fraud-detector, version 1"]
  R2["Run: improved"] --> V2["fraud-detector, version 2"]
  A["alias: champion"] -.-> V2
  B["alias: challenger"] -.-> V1
  S["Live service"] --> A
```

**Registering** a model means giving a model from a run an official name. Three words matter:

| Word | Meaning | Changes? |
|---|---|---|
| **Registered model** | A name, such as `fraud-detector` | Rarely |
| **Version** | One concrete model under that name: 1, 2, 3 | A version's model never changes |
| **Alias** | A label that points to one version | Whenever you decide |

### Versions are numbered by arrival

MLflow gives the number. The first model you register under a name becomes version 1, the next one version 2. The number says nothing about quality. If you register the better model first, the better model is version 1. That is why the order mattered in this lab.

### Aliases are movable labels

An **alias** is a name for a version, chosen by you. Two are common, borrowed from boxing:

- **champion**: the model in use now
- **challenger**: the candidate that wants to replace it

An alias points to exactly one version. Setting `champion` on version 3 removes it from version 2 in the same step. There is never a moment with two champions.

Think of a street sign that says "Town Hall". When the town hall moves, the city moves the sign. Visitors who follow the sign still arrive. They never needed the street address.

Code follows the sign in the same way:

| Address in code | Meaning | After a release |
|---|---|---|
| `models:/fraud-detector/2` | Always version 2 | Must be edited |
| `models:/fraud-detector@champion` | Whatever is champion | Stays the same |

This is an old idea in software: **put a name between two things so that one can change without the other**.

### Aliases and the old "stages"

Older tutorials use **stages**: each version was in one of four fixed places, `None`, `Staging`, `Production` or `Archived`. MLflow marked stages as deprecated in version 2.9, which means "still there, but do not use it for new work".

| | Stages | Aliases |
|---|---|---|
| Names | Four fixed words | Any word you like |
| Labels per version | One | Several, or none |
| Example of a limit | No way to say "champion for Germany" | `champion-de`, `champion-uk` |

If a tutorial calls `transition_model_version_stage`, it was written for the old way.

## Step by step

Your [Day 20 server](../day-20-mlflow-server/) must be running, [`MLFLOW_TRACKING_URI`](../README.md#every-time-you-open-a-new-terminal) must be set, and `~/mlflow-lab/data` must hold the practice data.

### 1. Train two candidates

```bash
python "$REPO/03-mlflow/day-25-model-registry/start/train_candidates.py"
```

```text
baseline: f1_score=0.74
improved: f1_score=0.77
```

(I left out the lines with links.) [`start/train_candidates.py`](start/train_candidates.py) trains two real models on the practice data, so the scores differ from the lab's. The only difference between the two is `class_weight`. Fraud is rare, so a model can do well by ignoring it. `class_weight="balanced"` makes each fraud case count for more.

The script also **scales** the data before training. Remember that detail, because [Day 27](../day-27-registry-preprocessing/) depends on it.

### 2. Register them in the right order

I did this lab in the browser. [`solution/register_models.py`](solution/register_models.py) does the same in code. The heart of it:

```python
runs = client.search_runs(
    [experiment.experiment_id], f"attributes.run_name = '{run_name}'"
)
if len(runs) != 1:
    raise SystemExit(f"Expected one {run_name!r} run, found {len(runs)}.")
```

Run names are not unique. If two runs are called `improved`, which one did you mean? The script refuses to guess and stops.

```python
version = mlflow.register_model(f"runs:/{runs[0].info.run_id}/model", MODEL)
client.set_registered_model_alias(MODEL, alias, version.version)
```

- `runs:/<id>/model` is an address: "the model called `model` in this run".
- `register_model` creates the name if needed, adds a version, and returns it.
- The alias then points to that version.

```bash
python "$REPO/03-mlflow/day-25-model-registry/solution/register_models.py"
```

Between other messages you should see:

```text
fraud-detector v1: challenger
fraud-detector v2: champion
```

MLflow 3 also prints a warning that the run "has no artifacts at artifact path 'model'" and that it uses `models:/m-...` instead. This is harmless. MLflow 3 stores models separately from the run's other files, and it found the model there.

Run the script **once**. Each time it runs, it registers two more versions.

### 3. Load the champion

Save this as `who_is_live.py`:

```python
import mlflow

client = mlflow.MlflowClient()
version = client.get_model_version_by_alias("fraud-detector", "champion")
print("champion is version", version.version)

model = mlflow.pyfunc.load_model("models:/fraud-detector@champion")
print("loaded from run", model.metadata.run_id)
```

```bash
python who_is_live.py
```

It prints version 2. Question 1 of the operations team is answered, and so is question 3: the address in this script never has to change.

`pyfunc` is MLflow's common shape for all models. Whatever library made the model, you get an object with a `predict` method.

### 4. Practise a rollback

A **rollback** means returning to the previous version. Save this as `rollback.py`:

```python
import mlflow

client = mlflow.MlflowClient()
client.set_registered_model_alias("fraud-detector", "champion", 1)
```

```bash
python rollback.py
python who_is_live.py
```

Now version 1 is the champion. You copied no file and edited no service code. Version 1 now carries both aliases, `challenger` and `champion`, and version 2 has none.

Put it back for the next lessons: change `1` to `2` in `rollback.py` and run it again.

## What went wrong for me

I could not find the **Register Model** button. The instructions I followed said to open the run's **Artifacts** tab and select the `model` folder. In the lab's version of MLflow, the model was listed on the run's **Overview** tab instead, with the button beside it.

Two lessons came out of that. Menus move between versions, so check which version a guide was written for. And a script does not care where the button is.

## Common mistakes

| Mistake | Result | Fix |
|---|---|---|
| Registering in the wrong order | The version numbers do not match your plan | Register the older model first |
| Thinking the highest version is live | You debug the wrong model | Ask for the alias |
| Writing a version number in service code | Every release needs a code change | Load by alias |
| Moving the alias and expecting an instant change | The service still uses the old model | Reload or restart it |

## In real projects

- **A running service keeps the model it loaded when it started.** Moving the alias changes nothing until the service loads again. Plan how that happens.
- **Moving `champion` is a production release.** Limit who can do it, and record who did.
- **Let a rule decide.** A script that compares the challenger with the champion on the same test data is fairer than a feeling. [Day 73](../../08-monitoring/day-73-champion-challenger/) builds one.
- **Never delete old versions quickly.** The one you delete is the one you will want to roll back to.
- **Write a description.** "Trained on data up to March, balanced classes" helps the person who is on call.

## Check your understanding

<details>
<summary>1. You register a new model and it becomes version 3. Is it live?</summary>

No. Registering adds a version. The live service uses `champion`, which still points to version 2.
</details>

<details>
<summary>2. Why can an alias have only one version, while a version can have several aliases?</summary>

An alias must answer the question "which one?" with a single version. A version may play several roles at once, for example `champion-de` and `champion-uk`.
</details>

<details>
<summary>3. You moved <code>champion</code> back to version 1, but customers still get the bad answers. Why?</summary>

The service loaded version 2 into memory when it started. It has to reload.
</details>

## Exercises

1. Give version 1 an extra alias called `last-known-good`. When would that help?
2. Run `train_candidates.py` a second time, then `register_models.py`. Explain why it stops, and why that is better than picking one.
3. Write a script that prints every version of `fraud-detector` with its aliases. Start from `client.search_model_versions("name = 'fraud-detector'")` and look each version up with `client.get_model_version`.

## Summary

The registry turns a model from a run into an official, numbered version. An alias is a movable label for one version. Code that loads `models:/fraud-detector@champion` never changes: to release or roll back, you move the label and reload the service.

**Next:** [Day 26](../day-26-model-signature/) protects the model from bad input.
