# Day 42: Define a Feast Feature View (Entity + Field Schema)

**Symptom:** the feature view does not match the data behind it.
**Root cause:** a join key that does not exist, a wrong type and two missing features.
**Tools:** Feast

## Fix

```diff
-    join_keys=["id"],
+    join_keys=["customer_id"],

-        Field(name="amount", dtype=String),
+        Field(name="amount", dtype=Float32),
+        Field(name="hour", dtype=Int64),
+        Field(name="num_tx_past_day", dtype=Int64),
```

`is_fraud` is left out on purpose. It is the answer the model must predict, so a live request cannot supply it.

Full file: [`solution/features.py`](solution/features.py)

## Verify

`feast apply` prints what changed:

```text
Updated entity customer
        join_key: id -> customer_id
```

## Lesson

**`feast apply` succeeding does not mean the definition is right.** The [tests](../../tests/test_feast.py) apply the broken join key: there is no error. It fails later, when data is loaded.

## Production notes

*Added afterwards; not part of the lab.*

- In CI, run `feast apply` and then load a small sample. The second step is what finds a wrong column.
- Treat a feature's name and type as a contract. Create a new version instead of changing one that a live model uses.
