# Day 62: Implement A/B Testing for Model Deployment

**Goal:** send 80% of traffic to the old model and 20% to the new one.
**Tools:** Flask

## Fix

```python
version = "v1" if random.random() < 0.8 else "v2"
prediction = int(models[version].predict(row)[0])
return jsonify(is_fraud=prediction, model_version=version)
```

Full file: [`solution/ab_server.py`](solution/ab_server.py)

## Verify

Send 200 requests and count the versions. Expect about 160 and 40, not exactly. The [tests](../../tests/test_serving.py) allow 20 either way.

## Lesson

`model_version` is the most important field in the reply. Without it, you cannot tell which model made which prediction, and the test teaches you nothing.

## Production notes

*Added afterwards; not part of the lab.*

- **The same customer can get both models.** The choice is made again for every request. For a fair test, choose by customer: turn the customer ID into a number with a hash, and use that to pick a version.
- 40 requests are far too few to compare two fraud models, because fraud is rare. Work out the number you need before starting.
- Fraud is often confirmed weeks later. Log every prediction with its version, and join the real outcomes when they arrive.
- To compare models with no risk, run the new one in **shadow mode**: it scores the traffic, but its answers are only logged.
