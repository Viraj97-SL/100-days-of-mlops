# Day 60: Package a Model as a BentoML Service

**Goal:** serve a stored model with an API that is generated for you.
**Tools:** BentoML

## Fix

```python
@bentoml.service(traffic={"timeout": 10})
class FraudService:
    model_ref = bentoml.models.BentoModel("fraud_detector:latest")

    @bentoml.api
    def predict(self, amount: float, hour: int, num_tx_past_day: int) -> dict: ...
```

Full file: [`solution/service.py`](solution/service.py)

```bash
bentoml serve service:FraudService --port 3000
```

## Verify

```bash
bentoml models list
curl -X POST localhost:3000/predict -H 'Content-Type: application/json' \
  -d '{"amount":3200,"hour":23,"num_tx_past_day":5}'
```

The [tests](../../tests/test_serving.py) save a model, start the service in memory and score two payments.

## Lesson

BentoML builds the web server and the documentation page from the method's name and types. You write only the prediction.

Declaring the model as `model_ref` in the class also tells BentoML to include it when you package the service.

## Production notes

*Added afterwards; not part of the lab.*

- Use an exact model version. `latest` can change between testing and release.
- The model is in a folder on one machine. `bentoml build` and `bentoml containerize` turn the service into something you can deploy.
- Values kept on `self`, such as a list of past requests, are separate for each worker and lost on restart.
- Type hints do not check ranges. `hour=25` is accepted here, unlike on [Day 58](../day-58-fastapi/).
