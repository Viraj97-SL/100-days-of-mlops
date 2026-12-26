# Day 59: Run Batch Predictions on a Dataset

**Goal:** score a whole file at once, instead of one request at a time.
**Tools:** pandas, scikit-learn

## Fix

```python
df["prediction"] = model.predict(df[FEATURES].to_numpy()).astype(int)
```

Full file: [`solution/batch_predict.py`](solution/batch_predict.py)

## Verify

The output needs the same number of rows as the input, and only 0 or 1 in `prediction`.

## Lesson

**Choose columns by name.** My lab version passed the whole table to the model. That only works while the file keeps the same column order and has no extra columns.

The [tests](../../tests/test_serving.py) shuffle the columns. The solution still gives the right answers. Passing the values in file order gives a **wrong answer and no error**.

## Production notes

*Added afterwards; not part of the lab.*

- Train on a table with column names. scikit-learn then refuses columns in the wrong order. The lab's model was trained without names, so it cannot check.
- Write to a temporary file and rename it at the end. Otherwise a crash leaves half a file that looks complete.
- Save probabilities too. You can then change the threshold without scoring everything again.
- Read very large files in parts, with `pd.read_csv(chunksize=...)`.
