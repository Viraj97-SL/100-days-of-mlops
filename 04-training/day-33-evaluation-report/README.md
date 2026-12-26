# Day 33: Fix a Broken Evaluation Script and Metrics Report

**Time:** 60 minutes · **Tools:** scikit-learn, Matplotlib, MLflow

## What you will learn

- The four ways a yes/no prediction can turn out, and the table that shows them
- What accuracy, precision, recall, F1 and ROC AUC mean, worked out by hand
- Why a model that is 99% accurate can be worthless
- What a decision threshold is, and who should choose it

## The problem

Before any fraud model is released, your team requires a report with **five** scores and one picture, saved in the project's `reports/` folder. A release manager reads it and says yes or no.

A colleague wrote `evaluate.py` to produce it. The script runs and prints no error. But the release manager says that the report is not there, and when you find a copy, it is missing most of the scores.

You are done when:

1. `reports/metrics.json` contains exactly these five names: `accuracy`, `precision`, `recall`, `f1_score`, `auc_roc`
2. `reports/confusion_matrix.png` exists
3. One MLflow run holds the five scores and both files

## Theory

### Four outcomes

The model looks at a payment and says "fraud" or "not fraud". There are two ways to be right and two ways to be wrong:

| | Model says fraud | Model says not fraud |
|---|---|---|
| **Really fraud** | True positive (TP): caught it | False negative (FN): **missed fraud** |
| **Really not fraud** | False positive (FP): **false alarm** | True negative (TN): left in peace |

"Positive" means "the thing we are looking for". It does not mean good news. This table is called the **confusion matrix**, because it shows what the model confuses.

The two mistakes are not equal. A missed fraud loses money. A false alarm annoys an honest customer.

### A small example by hand

Ten payments. The model gives each one a probability of fraud, and we say "fraud" when it is 0.5 or higher.

| Payment | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Really fraud? | yes | yes | yes | no | no | no | no | no | no | no |
| Probability | 0.90 | 0.60 | 0.30 | 0.70 | 0.40 | 0.20 | 0.20 | 0.10 | 0.10 | 0.05 |
| Model says | fraud | fraud | no | fraud | no | no | no | no | no | no |

Count: payments 1 and 2 are caught (**TP = 2**), payment 3 is missed (**FN = 1**), payment 4 is a false alarm (**FP = 1**), and the other six are fine (**TN = 6**).

**Accuracy**: how many answers were right?

```text
(TP + TN) / all = (2 + 6) / 10 = 0.80
```

**Precision**: when the model shouts "fraud", how often is it right?

```text
TP / (TP + FP) = 2 / 3 = 0.67
```

**Recall**: of all the real fraud, how much did it catch?

```text
TP / (TP + FN) = 2 / 3 = 0.67
```

Think of a smoke alarm. An alarm that goes off every time you make toast has poor precision. An alarm that sleeps through a fire has poor recall.

**F1**: one number that is high only when precision and recall are **both** high.

```text
2 x precision x recall / (precision + recall) = 0.67
```

A normal average would be too kind. With precision 1.0 and recall 0.0, the average is 0.5, but F1 is 0.

### Why accuracy misleads

In real life, fraud is rare. Suppose 10 of 1,000 payments are fraud. Here is a "model" that needs no training:

```python
def predict(payment):
    return "not fraud"
```

It is right 990 times out of 1,000, so its accuracy is **99%**. Its recall is **0**: it has never caught anything. When one answer is much more common than the other, accuracy mostly measures how common it is. Always look at precision and recall too.

### ROC AUC: is the ranking good?

The scores above depend on the cut-off at 0.5. **ROC AUC** ignores the cut-off, and asks a different question: *if I take one fraud and one normal payment at random, how often does the fraud have the higher probability?*

- 1.0 means always: the ranking is perfect
- 0.5 means half the time: no better than a coin

In our example there are 3 x 7 = 21 such pairs. Payment 1 beats all seven normal payments. Payment 2 (0.60) loses to payment 4 (0.70). Payment 3 (0.30) loses to payments 4 and 5. That is 3 lost pairs, so AUC = 18 / 21 = **0.86**.

This explains an important detail in the code. AUC needs the **probabilities**. If you give it the final yes/no answers, the ranking is gone. On the practice data, I got 0.94 with the probabilities and 0.77 with the answers. Both run without an error.

### The threshold is a business decision

The cut-off is called the **decision threshold**. Lowering it catches more fraud and causes more false alarms. I measured this with the practice model on 40 test payments, 11 of them fraud:

| Threshold | Caught | Missed | False alarms | Precision | Recall |
|---|---|---|---|---|---|
| 0.2 | 10 | 1 | 4 | 0.71 | 0.91 |
| 0.4 | 8 | 3 | 1 | 0.89 | 0.73 |
| 0.5 | 6 | 5 | 0 | 1.00 | 0.55 |
| 0.7 | 5 | 6 | 0 | 1.00 | 0.45 |

Which is best? It depends on money. If a missed fraud costs 100 and a false alarm costs 5, then 0.5 costs 5 x 100 = 500, and 0.2 costs 1 x 100 + 4 x 5 = 120. The default of 0.5 treats both mistakes as equally bad, and they almost never are.

## Step by step

### 1. Prepare the folder

You need a trained model and test data. The practice script made both ([Set up once](../README.md#set-up-once)).

```bash
cd ~/training-practice && source env/bin/activate
export REPO=~/100-days-of-mlops
export MLFLOW_TRACKING_URI=sqlite:///mlflow.db
cp $REPO/04-training/day-33-evaluation-report/solution/evaluate.py .
```

### 2. Compare the report with the requirements

The broken script finished without an error, so there was no message to follow. The only way forward is to put the output next to the requirements and look for differences. There were three:

| Broken | Fixed |
|---|---|
| Report saved to `/tmp/metrics.json` | Saved in `reports/` |
| Only 2 of the 5 scores | Accuracy, precision, recall, F1 and AUC |
| A score named `f1` | Named `f1_score` |

The name matters because other programs read this file. A program that asks for `f1_score` does not guess that you meant `f1`.

### 3. Get the predictions in both forms

```python
preds = model.predict(X)
proba = model.predict_proba(X)[:, 1]
```

- `predict` gives the final answers, 0 or 1.
- `predict_proba` gives two columns: the probability of "not fraud" and of "fraud". `[:, 1]` means "every row, second column", because Python counts from 0.

### 4. Calculate the five scores

```python
metrics = {
    "accuracy": accuracy_score(y, preds),
    "precision": precision_score(y, preds),
    "recall": recall_score(y, preds),
    "f1_score": f1_score(y, preds),
    "auc_roc": roc_auc_score(y, proba),
}
```

Four of them use `preds`. Only AUC uses `proba`. The truth, `y`, always comes first. If you swap the order, precision and recall change places without a warning.

### 5. Save the report and the picture

```python
matplotlib.use("Agg")  # no display on a server
...
REPORTS.mkdir(exist_ok=True)
(REPORTS / "metrics.json").write_text(json.dumps(metrics, indent=2))
ConfusionMatrixDisplay.from_predictions(y, preds, cmap="Blues")
plt.savefig(REPORTS / "confusion_matrix.png", dpi=100)
```

`Agg` tells Matplotlib to draw into a file, because a server has no screen. It must come before `import matplotlib.pyplot`.

### 6. Run it and read the result

```bash
python evaluate.py
cat reports/metrics.json
```

```text
{
  "accuracy": 0.875,
  "precision": 1.0,
  "recall": 0.5454545454545454,
  "f1_score": 0.7058823529411765,
  "auc_roc": 0.9435736677115987
}
```

You may also see a warning that the model "was fitted without feature names". The practice model was trained on plain numbers without column names. The warning does not change the scores here.

Now read it like a release manager. Accuracy of 0.875 sounds good. Precision of 1.0 means no false alarms. But recall of 0.55 means that the model **missed 5 of the 11 frauds**. The high AUC says that the ranking is good, so a lower threshold may help more than a new model.

Open `reports/confusion_matrix.png`, and find the 5 in the "really fraud, model says no" corner. The full file is [`solution/evaluate.py`](solution/evaluate.py).

## Common mistakes

| Mistake | Result |
|---|---|
| Reporting only accuracy on rare events | A useless model looks excellent |
| Giving `preds` to `roc_auc_score` | A wrong, lower AUC and no error |
| Swapping `y` and `preds` | Precision and recall change places |
| Evaluating on the training data | The score measures memory, not skill |

## In real projects

- **Choose the threshold from real costs**, together with the people who pay for both kinds of mistake. Choose it on separate data, not on the final test set, or the score becomes too optimistic.
- **Mind the size of the test set.** With 40 rows, one single payment changes accuracy by 2.5 points. "87.5%" and "90%" may be the same model on a different day.
- **Check the report with code.** A short test that compares the keys with the required list would have caught two of the three bugs. The [tests](../../tests/test_training.py) for this day do that.

## Check your understanding

<details>
<summary>1. A model flags 50 payments as fraud. 40 really are. There were 100 frauds in total. What are the precision and recall?</summary>

Precision is 40 / 50 = 0.80. Recall is 40 / 100 = 0.40. When it speaks, it is usually right, but it misses most of the fraud.
</details>

<details>
<summary>2. You lower the threshold from 0.5 to 0.2. What happens to recall, precision and AUC?</summary>

Recall rises or stays the same. Precision usually falls, because there are more false alarms. AUC does not change, because it does not use a threshold.
</details>

<details>
<summary>3. Your model scores 95% accuracy, and 95% of payments are not fraud. Is it useful?</summary>

You cannot tell yet. Always answering "not fraud" would give the same accuracy. Look at the recall.
</details>

## Exercises

1. Write a loop over the thresholds 0.1 to 0.9 that prints the total cost, with your own prices for missed fraud and false alarms. Which threshold wins? Does it change when a false alarm costs 50?
2. Replace the model with scikit-learn's `DummyClassifier(strategy="most_frequent")`. Which of the five scores still looks respectable?
3. Write a test that fails if `metrics.json` has a missing or extra key.

## Summary

A yes/no prediction can go wrong in two ways, and accuracy hides which one. Precision counts false alarms, recall counts missed cases, and AUC judges the ranking. A script that finishes is not a script that is right: compare its output with the requirements.

**Next:** [Day 34](../day-34-cross-validation/) asks what to do when 40 test rows are too few to trust.
