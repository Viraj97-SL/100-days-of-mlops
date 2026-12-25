# Day 27: Load Model from Registry with Custom Preprocessing

**Symptom:** `NameError: name 'wrapper' is not defined`
**Root cause:** pasted code used a different variable name from the script.
**Tools:** MLflow, pandas, NumPy

## Problem

Load the `champion` model, scale the inputs, and write ten predictions to a CSV file.

## Root cause

The script created `predictor`. The code I pasted in called `wrapper`.

## Fix

```diff
-df['prediction'] = wrapper.predict(context=None, model_input=df)
+inputs['prediction'] = predictor.predict(None, inputs.values)
```

I also used the script's existing `inputs` table instead of reading the file twice. Full file: [`solution/predict_with_preprocessing.py`](solution/predict_with_preprocessing.py)

## Verify

The output should have one prediction for each input row.

## Lesson

Read the surrounding code before pasting into it. The data and the predictor both existed already, under other names.

## Production notes

*Added afterwards; not part of the lab.*

**The lab's design has a real flaw: the same transaction can get a different answer.** The average and spread used for scaling come from the batch being scored. I tested one transaction of 100 in two batches:

| Batch | Prediction for the 100 transaction changes? |
|---|---|
| 100, 10, 20 | Here it looks large |
| 100, 900, 950 | Here it looks small, and **the prediction flips** |

The [test](../../tests/test_mlflow.py) keeps this on record. To fix it:

- Calculate the scaling values once, from the training data, and save them with the model.
- Better, train a scikit-learn `Pipeline` containing both the scaler and the model, and register that.
