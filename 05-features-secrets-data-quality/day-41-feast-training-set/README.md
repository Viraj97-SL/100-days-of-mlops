# Day 41: Scaffold a Feast Feature Repository and Build a Training Set

**Goal:** build training data from a feature store without looking into the future.
**Tools:** Feast, pandas

## Fix

```bash
feast init feature_repo
cd feature_repo/feature_repo
feast apply
```

```python
store.get_historical_features(entity_df=events, features=FEATURES).to_df()
```

Full file: [`solution/build_training_set.py`](solution/build_training_set.py)

## Verify

The [tests](../../tests/test_feast.py) build the lab's training set. A second test gives one customer an amount of 11 in January and 901 in March:

| Event date | Amount joined |
|---|---|
| 1 February | 11 |
| 1 April | 901 |

The February event does not see the March value.

## Lesson

This is called a **point-in-time join**. Each event gets the values known at that moment. A plain join on the latest value would leak the future into training, and the model would look better than it really is.

## Production notes

*Added afterwards; not part of the lab.*

- Set each feature's timestamp to when it became **available**, not when the event happened. Data that arrives a day late must not look as if it was there.
- The registry here is a local file. A team needs a shared one, updated by CI rather than from laptops.
- Save the event list and the Feast code version with the model, so the training set can be rebuilt.
