# Day 34: Fix a Broken Cross-Validation Loop (Stratified + Aggregates)

**Time:** 50 minutes · **Tools:** scikit-learn, MLflow

## What you will learn

- Why one train/test split can fool you, and how cross-validation helps
- What stratification is, and when a plain split goes badly wrong
- How to read a mean together with its spread
- How to group related MLflow runs as a parent with children
- What data leakage is

## The problem

On Day 32, the same method scored between 0.725 and 0.925, depending only on which 40 payments landed in the test set. A single score is not enough to decide which fraud model is better.

The team therefore tests each candidate **five times**, on five different parts of the data. The loop that does this exists, but two parts are unfinished: it does not calculate the scores of each round, and MLflow shows only one line for the whole experiment. If one round went badly, nobody can see it.

You are done when:

1. MLflow shows one **parent** run with **five child runs** below it, each with its own accuracy, F1 and ROC AUC
2. `reports/cv_results.json` holds the average and the spread of each score, plus the five separate results

## Theory

### Five exams instead of one

**Cross-validation** cuts the data into equal parts, called **folds**. Then it trains several times. Each time, a different fold is the exam, and the rest is for studying:

| Round | Fold 1 | Fold 2 | Fold 3 | Fold 4 | Fold 5 |
|---|---|---|---|---|---|
| 1 | **test** | train | train | train | train |
| 2 | train | **test** | train | train | train |
| 3 | train | train | **test** | train | train |
| 4 | train | train | train | **test** | train |
| 5 | train | train | train | train | **test** |

Every row is in the test set exactly once. No model is ever tested on a row it trained on. With `k` folds, this is called k-fold cross-validation. The cost is clear: five trainings instead of one.

These five models are only for measuring. When you have chosen a method, you usually train one final model on all the training data.

### Average and spread

Five rounds give five scores. Report two numbers:

- the **mean** (average): how good is it usually?
- the **standard deviation**, or `std`: how far are the scores typically from that average?

Two candidates might look like this:

| | Fold scores | Mean | Std |
|---|---|---|---|
| A | 0.78, 0.80, 0.79, 0.81, 0.82 | 0.80 | 0.01 |
| B | 0.95, 0.60, 0.90, 0.65, 0.90 | 0.80 | 0.14 |

The averages are equal, but B depends heavily on which data it sees. You would not want to explain a week of 0.60 to your boss.

### Stratification: a fair share of fraud in every fold

Fraud is the rare answer. If you cut the data without thinking, one fold may get very little of it. **Stratified** splitting keeps the share of each answer the same in every fold.

I counted the frauds per fold in the practice data (55 in 200 rows):

| Splitter | Frauds in the five folds |
|---|---|
| `KFold`, rows in file order | 10, 13, 9, 11, 12 |
| `KFold`, on a file **sorted by label** | **0, 0, 0**, 15, 40 |
| `StratifiedKFold`, on either file | 11, 11, 11, 11, 11 |

The middle row is a disaster, and it happens easily: many exports are sorted. Three folds contain no fraud at all, so recall and F1 cannot say anything useful there. In the last fold, every row is fraud.

### Parent and child runs

MLflow normally shows a flat list. Five folds of three candidates would be fifteen lines with no visible connection. A **nested run** is a run inside another run:

```mermaid
flowchart TD
  P["cv-parent: mean and spread"] --> A["fold-1"] & B["fold-2"] & C["fold-3"] & D["fold-4"] & E["fold-5"]
```

The parent holds the summary, and the children hold the details. In the web page, you can open and close the group. Technically, MLflow stores a tag on each child, `mlflow.parentRunId`, that points at the parent.

### Data leakage: when the exam slips into the lesson

Cross-validation is honest only if the test fold stays hidden. **Leakage** means that information from the test data reaches the training by accident.

A typical case is preparing the data *before* splitting it. I tested this with pure noise: 5,000 random columns, and labels chosen by coin flip. There is nothing to learn, so an honest score is about 0.5.

| Order of work | Accuracy |
|---|---|
| Choose the 20 best columns using **all** rows, then cross-validate | 0.85 |
| Choose the columns again **inside** each fold | 0.48 |

The first number is a complete illusion. Among 5,000 random columns, some match the labels by luck, and they were chosen while looking at the test rows.

## Step by step

### 1. Prepare the folder

See [Set up once](../README.md#set-up-once), then:

```bash
cd ~/training-practice && source env/bin/activate
export REPO=~/100-days-of-mlops
export MLFLOW_TRACKING_URI=sqlite:///mlflow.db
cp $REPO/04-training/day-34-cross-validation/solution/cross_validate.py .
```

### 2. Create the splitter

```python
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
```

`shuffle=True` mixes the rows first, in case the file has an order. The seed makes the folds the same each time ([Day 32](../day-32-reproducible-training/)).

### 3. Open the parent and loop over the folds

```python
with mlflow.start_run(run_name="cv-parent"):
    for index, (train, test) in enumerate(cv.split(X, y), start=1):
        model = RandomForestClassifier(max_depth=5, random_state=42)
        model.fit(X.iloc[train], y.iloc[train])
```

- `cv.split` gives **row numbers**, not data. `X.iloc[train]` picks those rows.
- It also needs `y`, because it must know where the fraud is to share it out.
- `enumerate(..., start=1)` counts 1, 2, 3, so the names match how people count.
- The model is created **inside** the loop, so each round starts from zero.

### 4. Score the fold and log it as a child

```python
        preds = model.predict(X.iloc[test])
        proba = model.predict_proba(X.iloc[test])[:, 1]
        fold = {
            "accuracy": accuracy_score(y.iloc[test], preds),
            "f1": f1_score(y.iloc[test], preds),
            "roc_auc": roc_auc_score(y.iloc[test], proba),
        }
        with mlflow.start_run(run_name=f"fold-{index}", nested=True):
            mlflow.log_param("fold", index)
            mlflow.log_metrics(fold)
```

The important word is `nested=True`. Without it, MLflow stops with an error, because a run is already open. The scores were explained on [Day 33](../day-33-evaluation-report/).

### 5. Summarise in the parent

```python
report[f"mean_{name}"] = float(np.mean(values))
report[f"std_{name}"] = float(np.std(values))
```

This code sits after the loop but still inside the parent's `with` block, so the summary lands on the parent. `float(...)` turns NumPy's number type into a normal Python number. The full file is [`solution/cross_validate.py`](solution/cross_validate.py).

### 6. Run it and read the folds

```bash
python cross_validate.py
cat reports/cv_results.json
```

| Fold | Accuracy | F1 | ROC AUC |
|---|---|---|---|
| 1 | 0.900 | 0.818 | 0.950 |
| 2 | 0.925 | 0.857 | 0.972 |
| 3 | 0.850 | 0.727 | 0.904 |
| 4 | 0.850 | 0.727 | 0.925 |
| 5 | 0.900 | 0.800 | 0.884 |
| **Mean** | **0.885** | **0.786** | **0.927** |
| **Std** | 0.030 | 0.051 | 0.031 |

An honest summary is "F1 of about 0.79, give or take 0.05". If a new model gets 0.80, that is no proof of progress.

### 7. Check the family tree

```bash
python -c "
import mlflow
runs = mlflow.search_runs(experiment_names=['fraud-detection-cv'])
print(runs[['tags.mlflow.runName', 'tags.mlflow.parentRunId']])"
```

The five folds should all show the same parent ID, and `cv-parent` should show none. The [tests](../../tests/test_training.py) check this, and check that the reported average matches the five children.

## Common mistakes

| Mistake | Result |
|---|---|
| Plain `KFold` on rare events or sorted files | Folds with almost no fraud |
| Reporting only the mean | An unstable model looks fine |
| Creating the model outside the loop with `warm_start=True` | Later folds can keep what earlier folds learned |
| Scaling or choosing columns before splitting | Leakage, and scores that are too good |
| Forgetting `nested=True` | `Run with UUID ... is already active` |

## In real projects

- **Put the preparation inside each fold.** A scikit-learn `Pipeline` joins the preparation and the model, so both are fitted only on the training part.
- **Respect time.** If fraud patterns change, use `TimeSeriesSplit`. Random folds let the model learn from the future, which it cannot do in real life.
- **Keep one customer in one fold** with `GroupKFold`. Otherwise the model may recognise the person instead of the fraud.
- Keep a final test set that takes no part in cross-validation, and use it once, at the end.

## Check your understanding

<details>
<summary>1. With 5 folds and 200 rows, how many models are trained, and on how many rows each?</summary>

Five models, each on 160 rows and tested on the other 40.
</details>

<details>
<summary>2. Model A has a mean F1 of 0.79 and a std of 0.05. Model B has 0.80 and 0.05. Which one is better?</summary>

You cannot tell. The difference is much smaller than the normal variation between folds.
</details>

<details>
<summary>3. Why is it wrong to fill in missing amounts with the average of the whole file before cross-validation?</summary>

The average includes the test rows, so a little information about them reaches the training. The effect is often small, but the test is no longer clean. Calculate the average inside each fold.
</details>

## Exercises

1. Sort the data by `is_fraud`, replace the splitter with `KFold(5)`, and run the script. What do the F1 scores and warnings tell you?
2. Try 3 folds and 10 folds. How do the mean, the spread and the running time change?
3. Add `cv_type` as a parameter on the parent run, so that a reader can see which splitter was used.

## Summary

Cross-validation gives every row one turn in the exam, and turns one lucky number into an average with a spread. Stratify when one answer is rare, keep all preparation inside the fold, and use nested runs so that the details stay visible.

**Next:** [Day 35](../day-35-optuna-tuning/) uses these scores to search for better settings.
