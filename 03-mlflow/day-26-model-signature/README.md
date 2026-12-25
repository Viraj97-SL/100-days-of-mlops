# Day 26: Log a Model with a Signature and Validate Inputs

**Goal:** make a model reject badly formed requests.
**Tools:** MLflow, scikit-learn, pandas

## Fix

```python
signature = infer_signature(X, model.predict(X))
mlflow.sklearn.log_model(model, name="model", signature=signature, input_example=X)
```

Full file: [`solution/log_with_signature.py`](solution/log_with_signature.py)

## Verify

The [tests](../../tests/test_mlflow.py) load the saved model and send two requests:

| Request | Result |
|---|---|
| `amount` and `num_txn` | Prediction returned |
| `amount` only | Rejected, and the error names `num_txn` |

## Lesson

A signature is a contract. Without one, a wrong input may still produce a number, which is worse than an error.

My script worked but printed several warnings. They were worth reading:

- **Integer columns cannot hold missing values.** If `num_txn` could ever be empty, store it as a decimal type (`float64`) before creating the signature.
- **`artifact_path` is deprecated.** The solution uses `name` instead.
- **Pickle files can run code when loaded.** Only load models you trust.

## Production notes

*Added afterwards; not part of the lab.*

- A signature checks names and types, not meaning. An `amount` of `-5` still passes. Add range checks before the model.
- Create the signature from realistic data. A small, clean sample gives a contract that real data will break.
- Check that `input_example` holds no personal data, because it is saved with the model.
