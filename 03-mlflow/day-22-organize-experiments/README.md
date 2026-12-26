# Day 22: Create and Organize MLflow Experiments

**Time:** 25 minutes · **Tools:** MLflow

## What you will learn

- What an experiment is, and when to create a new one
- How tags make experiments easy to find and to own
- Why a script beats clicking, and what "safe to run twice" means
- What experiments do **not** protect

## The problem

Your MLflow server has become popular. The fraud team logs its runs there, and so does the churn team, which predicts which customers will leave. Everybody uses the `Default` experiment, because nobody chose anything else.

The result is one long list. A fraud model with an F1 of 0.80 stands next to a churn model with 0.91. Someone sorts by score and concludes that the churn model is "better", although the two solve different problems. And when a strange run appears, nobody knows whom to ask.

You need to create two experiments, each with a tag that names its owner:

| Experiment | Tag | Description |
|---|---|---|
| `fraud-detection` | `team=ml-platform` | Required |
| `churn-prediction` | `team=analytics` | Not required |

## Theory

### What an experiment is

An **experiment** is a named group of runs that answer the same question. "Which settings give the best fraud model?" is one question, so all those runs belong together.

A good test: **would I put these two runs in the same table and compare their scores?** If yes, use the same experiment. If no, use two.

| Situation | Same experiment? |
|---|---|
| Fraud model with depth 5 and with depth 10 | Yes |
| Fraud model with another algorithm, same test data | Yes |
| Fraud model and churn model | No |
| Fraud model scored on completely different test data | Usually no, because the scores are not comparable |

### Names and IDs

An experiment has a **name** that you choose and an **ID** that the server assigns. `Default` has ID `0`. Names must be unique on the server. Most API calls want the ID, so scripts often look up the name first and then use the ID.

### Tags

A **tag** is a small label with a key and a value, such as `team=analytics`. Tags can be put on experiments, on runs and on registered models. They do not affect training. They are for people and for searching: "show me everything that belongs to the analytics team".

A tag is better than putting the information in the name. If the project moves to another team, you change a tag. If the name were `analytics-churn-prediction`, you would have to rename the experiment and every script that uses it.

### The description is a tag as well

The text box called "Description" in the browser is stored as a tag with a special key: `mlflow.note.content`. Tags that start with `mlflow.` are reserved for MLflow itself. Knowing this one is useful, because it lets a script write the description.

### Idempotent scripts

You can create experiments by clicking, or with a script. A script can be reviewed, repeated on a new server, and read later by someone who wants to know what was done.

But a setup script will be run more than once: after a crash, on a new machine, by a colleague who is not sure. The second run must not fail and must not create duplicates. The word for this is **idempotent**: doing it twice has the same effect as doing it once. A light switch with separate ON and OFF buttons is idempotent, because pressing ON twice leaves the light on. A single toggle button is not.

## Step by step

Your [Day 20 server](../day-20-mlflow-server/) must be running, and [`MLFLOW_TRACKING_URI`](../README.md#every-time-you-open-a-new-terminal) must be set.

### 1. Describe what you want

I did this lab by clicking in the browser. The script in [`solution/create_experiments.py`](solution/create_experiments.py) does the same in code. It starts with plain data:

```python
EXPERIMENTS = {
    "fraud-detection": {
        "team": "ml-platform",
        "mlflow.note.content": "Detects fraudulent transactions.",
    },
    "churn-prediction": {"team": "analytics"},
}
```

Keeping the data apart from the logic means that adding a third project is one more line, not more code.

### 2. Find or create

```python
client = MlflowClient()
existing = client.get_experiment_by_name(name)
if existing:
    experiment_id = existing.experiment_id
else:
    experiment_id = client.create_experiment(name)
```

- `MlflowClient` is the more detailed Python interface to the server. It finds the server through `MLFLOW_TRACKING_URI`.
- `get_experiment_by_name` returns `None` when nothing is found.
- `create_experiment` returns the new ID. If the name exists, it raises `RESOURCE_ALREADY_EXISTS`, which is why the script looks first.

This "look, then create" step makes the script safe to repeat.

### 3. Set the tags

```python
for key, value in tags.items():
    client.set_experiment_tag(experiment_id, key, value)
```

Setting a tag that already exists replaces its value, so this part is idempotent by nature.

### 4. Run it twice

```bash
python "$REPO/03-mlflow/day-22-organize-experiments/solution/create_experiments.py"
python "$REPO/03-mlflow/day-22-organize-experiments/solution/create_experiments.py"
mlflow experiments search
```

Both times it prints the same:

```text
fraud-detection: ready
churn-prediction: ready
```

The last command lists `Default`, `fraud-detection` and `churn-prediction`, once each. The [tests](../../tests/test_mlflow.py) also run the script twice and check the tags.

### 5. Look at the result in the browser

Refresh `http://localhost:5000`. Open `fraud-detection` and find the description and the tag. Then edit the description in the browser, run the script again, and look once more. The script wins: it sets the text back.

That is worth thinking about. Once a script manages something, change the script, not the browser.

### 6. Send a run to an experiment

```python
mlflow.set_experiment("fraud-detection")
```

Put this line before `start_run()`, and the run goes to that experiment. You will use it from Day 23 on. If the name does not exist, `set_experiment` **creates it**.

## Break it on purpose

That convenience has a price. Save this as `typo.py`:

```python
import mlflow

mlflow.set_experiment("fraud-detecton")
```

```bash
python typo.py
mlflow experiments search
```

There is no error. MLflow only mentions that the experiment does not exist and that it is creating one. You now have a new experiment with a spelling mistake, and any run would go into it. Remove it with `mlflow experiments delete --experiment-id ID`, using the ID from the list.

## Common mistakes

| Mistake | Result | Fix |
|---|---|---|
| Never calling `set_experiment` | Everything piles up in `Default` | Set it at the top of every training script |
| A new experiment for every run | Nothing can be compared | One experiment per question |
| Calling `create_experiment` without checking | The second run fails | Look first, as above |
| The team name as part of the experiment name | Renaming when ownership changes | Use a tag |

## In real projects

- **Prefer the script to the browser.** Keep it in Git, so there is a history of who added what and why.
- **Tag an owner on everything shared.** An experiment without an owner is never cleaned up, because nobody dares to delete it.
- **An experiment is a way to organise work, not a security boundary.** On a server without a login, every team can read and change every experiment. Permissions need a separate system.
- **Delete with care.** Deleting an experiment only hides it at first, and its name stays taken until it is removed permanently.

## Check your understanding

<details>
<summary>1. You train the same fraud model with 20 different settings. How many experiments, and how many runs?</summary>

One experiment with 20 runs. All of them answer the same question, and you want to compare them.
</details>

<details>
<summary>2. Which of these is idempotent: "set the tag team to analytics" or "append a line to a file"?</summary>

Setting the tag. Doing it again changes nothing. Appending twice gives two lines.
</details>

<details>
<summary>3. A colleague says, "The salary model is in its own experiment, so other teams cannot see it." Is that right?</summary>

No. Experiments group runs. They do not hide them.
</details>

## Exercises

1. Add a third experiment, `credit-scoring`, with a team tag and a description. Change only the data at the top of a copy of the script.
2. Remove the "look first" check from your copy and run it twice. Read the error.
3. Use `client.search_experiments(filter_string="tags.team = 'analytics'")` to list the experiments of one team.

## Summary

An experiment groups runs that you want to compare. Tags record facts such as the owner without changing the name. Create experiments with a script that is safe to run twice, and remember that they organise work but do not protect it.

**Next:** [Day 23](../day-23-triage-runs/) picks the best run out of ten.
