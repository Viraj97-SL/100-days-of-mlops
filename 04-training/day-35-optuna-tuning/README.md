# Day 35: Fix a Broken Optuna Tuner with MLflow Logging

**Time:** 50 minutes · **Tools:** Optuna, MLflow, scikit-learn

## What you will learn

- What hyperparameter tuning is, and why trying everything is too slow
- The difference between grid search, random search and Bayesian search
- Why a search needs a direction, and what happens if it is wrong
- Why the best score of a search is always a little too good

## The problem

A random forest needs settings before it can train: how many trees, and how deep. Your team does not want to guess, so a script called `tune.py` tries 20 combinations and saves the best one to `configs/best_params.yaml`. The next training job will use that file.

Two things are wrong:

1. MLflow is empty. The script ran 20 experiments, and nobody can see any of them.
2. The saved settings are the **worst** ones it found. The script reports them as the best, and shows no error.

You are done when all 20 trials are in MLflow with their settings and their F1 score, and the saved file matches the trial with the highest F1.

## Theory

### What are we searching for?

[Day 31](../day-31-config-driven/) explained that **hyperparameters** are the settings you choose before training. Good values depend on the data, so no table can tell you the right ones. You try some, measure each with cross-validation ([Day 34](../day-34-cross-validation/)), and keep the best. This is called **hyperparameter tuning**.

Some vocabulary, as Optuna uses it:

| Word | Meaning |
|---|---|
| **Search space** | The values you allow, such as 50 to 500 trees and a depth of 3 to 20 |
| **Trial** | One attempt with one combination |
| **Objective** | A function that takes a trial and returns its score |
| **Study** | The whole search |

### Why not try everything?

50 to 500 trees is 451 values. A depth of 3 to 20 is 18 values. Together that makes 451 x 18 = **8,118** combinations. My 20 trials took about 15 seconds, so trying everything would take well over an hour, for only two settings and 200 rows. Every extra setting multiplies the time again.

There are three common ways to choose which ones to try:

**Grid search** tries a fixed list, such as 100, 300 and 500 trees with depths 5, 10 and 15. It is easy to understand, but it wastes effort. If the number of trees hardly matters, those nine trials tested only three useful depths.

**Random search** picks combinations at random. With nine trials, you get about nine different depths. It is surprisingly hard to beat when only one or two settings really matter.

**Bayesian search** learns as it goes. It looks at the results so far, and tries more often where the results were good. Imagine looking for the warmest spot in a dark room. Random search jumps around the whole time. Bayesian search notices that it is warmer near the left wall, and walks that way.

```mermaid
flowchart LR
  S["Suggest settings"] --> T["Train and score"] --> L["Learn: where were the good scores?"] --> S
```

Optuna's default method is of this third kind. It is called **TPE** (Tree-structured Parzen Estimator). In plain words, it divides past trials into "good" and "the rest", and suggests values that look more like the good group. It needs some experience first, so by default its first 10 trials are random.

### Direction: is high good or bad?

The search compares numbers. It does not know what they mean. For F1, higher is better. For an **error** or a **loss**, lower is better. You must say which:

| You return | Direction |
|---|---|
| F1, accuracy, AUC | `maximize` |
| Error, loss, cost, time | `minimize` |

Optuna **minimises unless told otherwise**. If you return F1 and forget the direction, it searches carefully for the worst model and reports it as the best. Nothing can warn you, because from Optuna's point of view it did exactly what you asked.

### The winner's score is too good

Give 20 people a coin and ask each to throw it ten times. Somebody may get eight heads. That person is not better at throwing coins.

The same happens in a search. Each score is partly skill and partly luck, and you pick the highest. So the winning score includes some good luck, and it will usually be lower on new data. The only honest check is data that the search never saw.

## Step by step

### 1. Prepare the folder

See [Set up once](../README.md#set-up-once), then:

```bash
cd ~/training-practice && source env/bin/activate
export REPO=~/100-days-of-mlops
export MLFLOW_TRACKING_URI=sqlite:///mlflow.db
cp $REPO/04-training/day-35-optuna-tuning/solution/tune.py .
```

### 2. Read the objective

```python
def objective(trial, X, y) -> float:
    params = {
        "n_estimators": trial.suggest_int("n_estimators", 50, 500),
        "max_depth": trial.suggest_int("max_depth", 3, 20),
    }
```

`suggest_int` means "give me a whole number in this range". The range is the search space, and the method behind it decides which number you get.

### 3. Give every trial its own run

This was the first fix. The broken script calculated the score and logged nothing.

```python
    with mlflow.start_run():
        mlflow.log_params(params)
        model = RandomForestClassifier(**params, random_state=42)
        cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)
        score = float(cross_val_score(model, X, y, cv=cv, scoring="f1").mean())
        mlflow.log_metric("f1_score", score)
    return score
```

- `start_run` is **inside** the objective, so 20 trials make 20 runs.
- `cross_val_score` does the whole loop from Day 34 in one line. Here it uses three folds.
- The folds have a fixed seed, so every trial sits the same exam. Without that, the search would partly reward easy folds.
- `log_params` records the question and `log_metric` records the answer. You need both.

### 4. Set the direction

```diff
-optuna.create_study(direction="minimize")
+optuna.create_study(direction="maximize")
```

The solution also adds a seed: `sampler=optuna.samplers.TPESampler(seed=42)`. Without it, each search tries different settings.

### 5. Run it

```bash
python tune.py
cat configs/best_params.yaml
```

Optuna prints one line per trial. Here is the best one, and the final file:

```text
Trial 7 finished with value: 0.8022703818369452 and parameters: {'n_estimators': 132, 'max_depth': 6}.
max_depth: 6
n_estimators: 132
```

### 6. Check the file against MLflow

Do not trust the word "best". Compare:

```bash
python -c "
import mlflow
runs = mlflow.search_runs(
    experiment_names=['hyperopt-tuning'], order_by=['metrics.f1_score DESC'])
print(runs[['params.n_estimators', 'params.max_depth', 'metrics.f1_score']].head(3))"
```

The first row should match the file. The full script is [`solution/tune.py`](solution/tune.py).

### 7. Ask whether the search was worth it

I trained two models on the full training data and tested them on `data/test.csv`, which the search never saw:

| Settings | F1 in the search | F1 on new data |
|---|---|---|
| Tuned: 132 trees, depth 6 | 0.802 | 0.706 |
| scikit-learn's defaults | not measured | 0.706 |

The tuned model was **no better at all** on the new data. The test set is small, so this is not the last word. But look at the 20 trials: most scored between 0.76 and 0.80, which is less than the normal spread between folds. On 200 rows, more data would help more than more tuning.

## What went wrong for me

My first attempt at the lab failed. I had fixed part of the script, but the score itself was never logged:

> tune.py does not call `mlflow.log_metric(...)`. Each trial's mean F1 must be logged as a metric named f1_score.

The script ran well, and its printed output looked right. I had not checked MLflow, which was the point of the task. A trial with settings but no score is like an exam paper without a mark.

## Break it on purpose

Change `"maximize"` to `"minimize"` and run the script again. In my test it saved 53 trees and a depth of 19, with an F1 of 0.747. That was the lowest score of its 20 trials. The program ended normally.

The first ten trials were the same in both searches, because they are random with the same seed. After that, the searches moved apart: one towards the good area, the other away from it. The [tests](../../tests/test_training.py) run the search both ways and check that `minimize` really picks the worst.

## Common mistakes

| Mistake | Result |
|---|---|
| Forgetting `direction` with a score | The worst settings are saved as the best |
| One MLflow run around the whole search | MLflow refuses to change a parameter that is already logged |
| Different folds in each trial | Trials are compared on different exams |
| Search space too narrow | The best value sits at the edge, and the true best is outside |

## In real projects

- **Test the winner on data the search never saw**, and report that score, not the score from the search.
- **Save the study to a database** (`storage="sqlite:///optuna.db"`, `load_if_exists=True` and a study name). A long search can then continue after a crash.
- **Seed the sampler** so that a colleague can repeat your search.
- Set a limit on time as well as on trials, with `timeout=`. Computers cost money.

## Check your understanding

<details>
<summary>1. You tune a model that predicts house prices, and return the average error in euros. Which direction?</summary>

`minimize`. A smaller error is better.
</details>

<details>
<summary>2. Why are the first ten TPE trials no smarter than random search?</summary>

The method learns from past results, and at the start there are none. It uses random trials to collect some experience.
</details>

<details>
<summary>3. Your search over 500 trials reports an F1 of 0.91. What do you tell your manager?</summary>

That 0.91 is probably too optimistic, because it is the luckiest of 500 results. First test the chosen settings on untouched data, then report that number.
</details>

## Exercises

1. Write a grid search with nine combinations, and compare its best score with Optuna's best after nine trials.
2. Add a third setting, `min_samples_leaf` from 1 to 10. Does the best score improve by more than the spread between folds?
3. Add a check at the end of `tune.py` that compares the saved settings with the highest F1 in MLflow, and stops with an error if they differ. Would it catch the wrong direction?

## Summary

Tuning is a search through settings, and clever methods learn from earlier trials instead of trying everything. Tell the search which direction is good, log every trial with its score, and treat the winning score as optimistic until fresh data confirms it.

**Next:** [Day 36](../day-36-model-bakeoff/) compares different kinds of model, not only different settings.
