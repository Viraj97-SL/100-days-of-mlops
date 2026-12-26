# Day 73: Promote a Retrained Model via a Champion/Challenger Gate

**Time:** 50 minutes · **Tools:** MLflow, scikit-learn

## What you will learn

- Why a newer model is not always a better one
- What F1 measures, and why it suits fraud better than accuracy
- What "champion" and "challenger" mean
- How an MLflow alias switches models without changing any code
- How to trace an error back to a step that failed earlier

## The problem

The drift alert fired. An automatic job trained the fraud model again on newer data and registered it as version 2. Version 1 still serves customers.

| Version | F1 score | Serves customers? |
|---|---|---|
| 1 | 0.71 | Yes |
| 2 | 0.82 | No |

It is tempting to add one line to the job: "after training, switch to the newest version". But the job runs at night with nobody watching. What if next month's data file is half empty, and the new model is terrible? The job would put it live with the same confidence.

You need a script that compares the two and switches **only if the new one is better**. If not, it must leave everything alone.

## Theory

### New does not mean better

Retraining can make a model worse. The new data may contain errors, may cover only a quiet week, or may be too small. Training still finishes without an error, because a bad model is a perfectly valid file.

### Champion and challenger

The names come from boxing:

- The **champion** is the model that serves customers now.
- The **challenger** is the new one that wants its place.

The champion keeps the title unless the challenger **beats** it. A draw is not enough. Every change carries some risk, and a draw offers nothing in return.

### What F1 measures

Accuracy is a poor judge for rare events, as [Day 68](../day-68-accuracy-panel/) explained. Two other numbers look only at the fraud side:

- **Precision:** of the payments that we flagged, how many were fraud?
- **Recall:** of all the fraud, how much did we flag?

Suppose there are 50 frauds. The model flags 40 payments, and 30 of them are fraud:

- precision = 30 / 40 = 0.75
- recall = 30 / 50 = 0.60

A model can cheat on either one. Flag everything, and recall is perfect. Flag only the single most obvious case, and precision is perfect. **F1** combines the two so that both must be good:

```text
F1 = 2 × precision × recall / (precision + recall)
   = 2 × 0.75 × 0.60 / (0.75 + 0.60)
   = 0.67
```

### A fair fight needs the same test

If version 1 was tested on last year's payments and version 2 on last month's, their scores cannot be compared. Two students who took different exams cannot be ranked by their marks.

Both models must be scored on the **same test data**, ideally recent data that neither has seen in training. So the champion has to be scored **again**. Its old score answers an old question.

The script today compares two stored scores. It cannot know how they were measured. Making sure of that is your job.

### Aliases: moving the sign, not the shop

How does the live service know which version to load? It should not have "version 1" in its code, because then every switch would need a new release.

MLflow offers an **alias**: a name that points to a version. The service loads this address:

```text
models:/fraud-detector@production
```

```mermaid
flowchart LR
  S["Live service asks for<br/>fraud-detector@production"] --> A(("production"))
  A -.->|before| V1["version 1, F1 0.71"]
  A ==>|after| V2["version 2, F1 0.82"]
```

To promote a model, you move the alias. To undo it, you move it back. No files are copied. The service sees the change the next time it loads the model. If it loads once at start, it needs a restart. [Day 25](../../03-mlflow/day-25-model-registry/) explains the registry in more detail.

## Step by step

### 1. Prepare

This lesson needs no Docker. In a new folder:

```bash
python -m venv .venv && source .venv/bin/activate
pip install "mlflow>=3" scikit-learn
export MLFLOW_TRACKING_URI=sqlite:///mlflow.db
```

The last line tells MLflow to keep its records in one small database file in this folder. Use the same terminal for every step, so that the scripts find it.

### 2. Register the models

Save this as `setup.py`:

```python
import mlflow
from sklearn.ensemble import RandomForestClassifier

mlflow.set_experiment("retraining")
for f1 in (0.71, 0.82, 0.82):
    with mlflow.start_run():
        mlflow.log_metric("f1_score", f1)
        model = RandomForestClassifier(n_estimators=5).fit([[0.0], [1.0]], [0, 1])
        mlflow.sklearn.log_model(
            model,
            name="model",
            registered_model_name="fraud-detector",
            skops_trusted_types=["sklearn.tree._tree.Tree"],
        )
mlflow.MlflowClient().set_registered_model_alias("fraud-detector", "production", "1")
```

The models are toys, and the scores are typed in. That is fine, because today's subject is the decision, not the training. It creates three versions: the champion, a better one, and one that is exactly as good as the second.

`skops_trusted_types` is explained below, because its absence is what broke my lab.

```bash
python setup.py
```

### 3. Read the gate

The whole script is [`solution/promote.py`](solution/promote.py). First, a helper that finds the score of a version:

```python
def f1_of(version: str) -> float:
    run_id = client.get_model_version(MODEL, version).run_id
    return client.get_run(run_id).data.metrics["f1_score"]
```

A registered version remembers the **run** (the training session) that created it, and the run holds the scores. If the score was never logged, the last line raises a `KeyError`. That is good: with no score there should be no promotion.

Then the decision:

```python
champion = client.get_model_version_by_alias(MODEL, ALIAS).version
old, new = f1_of(champion), f1_of(challenger)
if new > old:
    client.set_registered_model_alias(MODEL, ALIAS, challenger)
```

- It asks **who the champion is now**. It does not assume version 1.
- `>` means strictly greater, so a tie keeps the champion. With `>=`, a tie would switch.
- `set_registered_model_alias` moves the alias. This is the only line that changes anything.

### 4. Run it

```bash
cp /path/to/100-days-of-mlops/08-monitoring/day-73-champion-challenger/solution/promote.py .
python promote.py 2
```

```text
promoted v2: F1 0.82 beats 0.71 (v1)
```

### 5. Test the cases that must not switch

```bash
python promote.py 3
python promote.py 1
```

```text
kept v2: F1 0.82 (v3) does not beat 0.82
kept v2: F1 0.71 (v1) does not beat 0.82
```

Version 3 only draws, so version 2 stays. Notice that the script now treats version 2 as the champion, because it looked it up. A gate that has only ever said yes has not been tested.

### 6. Go back

If version 2 causes trouble with real customers, return to version 1 by hand:

```bash
python -c "from mlflow import MlflowClient; MlflowClient().set_registered_model_alias('fraud-detector', 'production', '1')"
```

The gate would refuse this, since 0.71 does not beat 0.82. A person who sees real damage must be able to overrule a score.

## What went wrong for me

I wrote the gate, ran it, and got this:

```text
RESOURCE_DOES_NOT_EXIST: Registered Model with name=fraud-detector not found
```

I kept looking at `promote.py`, and even pasted the code in again. But the message says exactly what is wrong: there is **no model**. The script that should have registered it had failed earlier, and I had not noticed. When I ran that setup script myself, the real error appeared (shortened):

```text
skops.io.exceptions.UntrustedTypesFoundException:
Untrusted types found in the file: ['sklearn.tree._tree.Tree'].
```

### What this error means

A saved model is a file, and loading it creates Python objects. In the older format, **pickle**, a harmful file can run any code on your computer when you open it. **skops** is a safer format: it loads only types that it knows, and asks you about the rest.

A random forest contains objects of the type `Tree`, which holds raw positions in memory tables. skops does not trust it automatically, because a manipulated file could make the program crash. After saving, MLflow tries to load the model and meets that refusal.

You tell it that this type is acceptable:

```python
skops_trusted_types=["sklearn.tree._tree.Tree"]
```

I reproduced the error with MLflow 3.19, scikit-learn 1.10 and skops 0.16, and this line fixed it. It is safe here because we trained the model ourselves. **Do not add it for a model that you downloaded**, and never copy the whole list of reported types only to silence the message. The list is the warning.

My lab log ends before the last successful run, so I cannot show that output. The results above come from my own run of the steps in this lesson. The project's tests also check a promotion, a tie, and the final position of the alias.

**What I learned:** an error tells you where the program *stopped*, not where the problem *began*. If something does not exist, look at the step that should have created it.

## Break it on purpose

Delete `mlflow.db`, remove the `skops_trusted_types` line from `setup.py` and run both scripts. With the versions above you get the two errors in the order in which they really happen: first the untrusted type, then the missing model.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Promoting the newest version automatically | A bad training run goes live | Compare first |
| Using `>=` | Changes without any benefit | Use `>` |
| Comparing scores from different test data | The comparison means nothing | Score both again on the same data |
| Writing the champion's number into the script | Wrong after the first promotion | Look up the alias |

## In real projects

- **Ask for a clear win.** 0.821 against 0.820 is probably chance, above all with a small test set. Require a margin, for example 0.01.
- **Check more than one number.** The new model should also be fast enough and should not get worse for an important group of customers.
- **Try it on real traffic first.** Let the challenger answer silently beside the champion, or give it 5% of requests, as in [Day 65](../../07-serving/day-65-canary-rollout/).
- **Record every decision**, including refusals: who, when, which scores. If the gate refuses five times in a row, your training has a problem.

## Check your understanding

<details>
<summary>1. The challenger has an F1 of 0.90 on last month's data. The champion scored 0.85 a year ago. Do you promote?</summary>

Not yet. The scores come from different data. Score the champion on last month's data too, and then compare.
</details>

<details>
<summary>2. Why does the live service load <code>@production</code> and not a version number?</summary>

So that promotion and going back need no code change. You only move the alias.
</details>

<details>
<summary>3. A model flags 10 payments, 9 of which are fraud. There were 90 frauds. What are its precision and recall?</summary>

Precision is 9/10 = 0.90. Recall is 9/90 = 0.10. It is rarely wrong when it speaks, but it misses almost everything. Its F1 is only 0.18.
</details>

## Exercises

1. Change the gate so that the challenger must win by at least 0.01. Test it with 0.82 against 0.825.
2. Add a fourth model without logging a score, and run the gate on it. Does the alias move?
3. Make the script write one line to a text file for each decision.

## Summary

A retrained model must earn its place. Score both models on the same data, promote only on a clear win, and move an alias so that going back takes seconds. If a tool says that something does not exist, check the step that should have created it.

**Next:** [Day 74](../day-74-business-metric/) measures what the managers ask about: money.
