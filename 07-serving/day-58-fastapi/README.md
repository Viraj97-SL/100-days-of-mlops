# Day 58: Serve an ML Model with FastAPI

**Goal:** serve the model, and reject bad input before it reaches the code.
**Tools:** FastAPI, Pydantic

## Fix

```python
class PredictRequest(BaseModel):
    amount: float = Field(gt=0)
    hour: int = Field(ge=0, le=23)
    num_tx_past_day: int = Field(ge=0)
```

Full file: [`solution/app.py`](solution/app.py)

```bash
uvicorn app:app --host 0.0.0.0 --port 8085
```

## Verify

| Request | Status |
|---|---|
| Valid payment | 200 |
| `hour: 25` | 422 |
| Missing field | 422 |

The [tests](../../tests/test_serving.py) check all three. `/docs` gives you a page to try it by hand.

## Lesson

One class does three jobs: it checks the input, documents the API and converts the types. On [Day 57](../day-57-flask-api/) I had to write those checks myself.

## Production notes

*Added afterwards; not part of the lab.*

- **The API and the data contract disagree.** `gt=0` rejects refunds, but on [Day 47](../../05-features-secrets-data-quality/day-47-debug-failing-checkpoint/) I changed the training data's rule to allow negative amounts. Agree on one rule and use it in both places.
- Avoid `except Exception` around the prediction. My lab version returned 400 for everything, which blames the caller for our own bugs.
- My lab version also kept every request in a list that never stopped growing. Use a log or a database.
