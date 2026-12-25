# Day 33: Fix a Broken Evaluation Script and Metrics Report

**Symptom:** the script runs, but the report is incomplete and in the wrong place.
**Root cause:** three mistakes that cause no error.
**Tools:** scikit-learn, Matplotlib, MLflow

## The three bugs

| Broken | Fixed |
|---|---|
| Report saved to `/tmp/metrics.json` | Saved in `reports/` |
| Only 2 of 5 metrics | Accuracy, precision, recall, F1 and AUC |
| Metric named `f1` | Named `f1_score` |

## Fix

```python
metrics = {
    "accuracy": accuracy_score(y, preds),
    "precision": precision_score(y, preds),
    "recall": recall_score(y, preds),
    "f1_score": f1_score(y, preds),
    "auc_roc": roc_auc_score(y, proba),
}
```

AUC uses `proba`, the probabilities. The others use `preds`, the final yes/no answers.

Full file: [`solution/evaluate.py`](solution/evaluate.py)

## Verify

The [tests](../../tests/test_training.py) check for exactly these five names and for the image.

## Lesson

A script that finishes is not a script that is right. All three bugs passed without an error, because nothing compared the output with the requirements.

## Production notes

*Added afterwards; not part of the lab.*

- **Accuracy misleads when fraud is rare.** If 1% of payments are fraud, always answering "not fraud" scores 99%. Look at precision and recall.
- Choose the decision threshold from real costs. The default of 0.5 treats missed fraud and false alarms as equally bad.
- The lab's test set has 40 rows, so a single row changes accuracy by 2.5 points.
