# Day 57: Serve an ML Model with Flask

**Symptom:** the API cannot be reached, and `/predict` does nothing.
**Root cause:** wrong port, and an unfinished handler.
**Tools:** Flask, scikit-learn

## Fix

```python
prediction = model.predict([[data[name] for name in FEATURES]])[0]
return jsonify(is_fraud=int(prediction))
```

The server must use port 8085 on `0.0.0.0`. `int(...)` matters because Flask cannot turn a NumPy number into JSON.

Full file: [`solution/app.py`](solution/app.py)

## What went wrong on the way

`pip install flask` failed with `error: externally-managed-environment`. Recent Linux versions protect the system's Python. Flask was already installed, so I could continue. Normally, use a virtual environment.

## Verify

```bash
curl -X POST localhost:8085/predict -H 'Content-Type: application/json' \
  -d '{"amount":3200,"hour":23,"num_tx_past_day":5}'
```

Send two very different payments. If the answers match, the API may not be reading your input. The [tests](../../tests/test_serving.py) do this.

## Lesson

**Do not fill in missing values with 0.** My lab version used `data.get("amount", 0.0)`. With a misspelt field, it would score a payment of 0 and return a confident answer. The solution returns an error that names the field.

## Production notes

*Added afterwards; not part of the lab.*

- `app.run()` is a development server. Use Gunicorn, as on [Day 66](../day-66-production-stack/).
- Do not send raw exception text to callers. It can reveal file paths and library details.
- Return the model version with each answer. You will need it when someone asks why a payment was blocked.
