# Day 43: Materialize Features and Read Them from the Online Store

**Symptom:** the load script succeeds, but writes zero rows.
**Root cause:** the end date was earlier than all of the data.
**Tools:** Feast, SQLite

## Root cause

`feast materialize-incremental` copies rows up to the date you give it. The data started in January 2024, and the script's date was before that. My notes do not record the exact date.

## Fix

In the lab I set the end date to `2025-01-01T00:00:00`. The version here uses the current time by default: [`materialize.sh`](solution/materialize.sh).

I then read the values back with `get_online_features`: [`fetch_features.py`](solution/fetch_features.py).

## Verify

```bash
./materialize.sh
python fetch_features.py
cat online_features.json      # amounts should not be null
```

## Lesson

None of these cases gives an error. The [tests](../../tests/test_feast.py) reproduce each one:

| Cause | Result |
|---|---|
| End date before the data | Nothing loaded |
| TTL too short for old data | Nothing loaded |
| End date in the future | Later rows with earlier dates are **skipped** |
| Unknown customer | `None` returned |

The TTL case surprised me. The first load starts at **today minus the TTL**, not at the end date minus the TTL. This is probably why the lab used ten years.

## Production notes

*Added afterwards; not part of the lab.*

- Avoid a future end date. Feast remembers it, and the next run starts from there.
- Alert when a load writes zero rows, or when the newest value is too old.
- Decide what the model does with `None`. Treating it as 0 invents data.
- `feast apply` runs **every** Python file in the folder. Put scripts behind `if __name__ == "__main__":`, or keep them elsewhere.
