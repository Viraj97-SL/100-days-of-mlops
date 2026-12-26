# Day 43: Materialize Features and Read Them from the Online Store

**Time:** 50 minutes · **Tools:** Feast, SQLite

## What you will learn

- Why a live service needs a second, faster store
- What "materialize" means, and how Feast decides which rows to load
- What a watermark is, and how one wrong date can skip data forever
- Four ways a load can succeed and still give you nothing

## The problem

The fraud features from [Day 42](../day-42-feast-feature-view/) are defined correctly. Now the live service needs them: a customer pays, and within a fraction of a second the model must know that customer's latest values.

The team has a script, `materialize.sh`, that should copy the values into a fast store. It runs without an error. But when the service asks for a customer, every value is empty.

You must:

- find out why the script copies **zero rows**, and correct it
- finish a second script, `fetch_features.py`, that reads the features back
- show a real amount for a customer who exists

The difficult part is that every command reports success.

## Theory

### Why the big table is too slow

The offline store holds every payment ever made. To find customer 3's latest value, a program would open a large file and search through it. For training, that is fine. For a live payment it is far too slow.

The **online store** keeps only the **latest** value for each customer, organised so that one lookup is very quick.

Think of a shop. The warehouse has everything, and finding one item takes time. The shelf near the till has one of each. The offline store is the warehouse, and the online store is the shelf.

Here the online store is **SQLite**, a small database in a single file. In production it is often Redis or a cloud database. The commands stay the same.

### Materialize means "fill the shelf"

**Materializing** copies the latest values from the offline store to the online store. It does not happen by itself. If nobody runs it, the shelf stays empty, or holds old goods.

```mermaid
flowchart LR
  A["Offline store: all rows"] -->|"materialize"| B["Online store: latest row per customer"]
  B -->|"get_online_features"| C["Live service"]
```

### Which rows are copied?

Feast copies the rows whose timestamp falls inside a **window**, from a start to an end:

- The **end** is the date you give.
- The **start** depends on whether Feast has loaded this view before.

| | Start of the window |
|---|---|
| First load | **Now minus the TTL** |
| Every later load | The end of the previous window |

TTL is the "time to live" from Day 41: the maximum age of a value.

### The watermark

Feast remembers where the last window ended. This remembered point is called a **watermark**, like the line that a flood leaves on a wall: everything below it has been covered.

It makes repeated loads cheap. If you load every hour, each run reads only the last hour. That is the "incremental" in `materialize-incremental`.

But the watermark records the date you **asked for**, not the date of the last row that was found. If you ask for a date in the future, Feast believes that everything up to that date is done. Rows that arrive later, with a timestamp before the watermark, are never looked at.

### Three dates that must agree

For any row to be loaded, this must be true:

```text
start of window  <=  time of the row  <=  end date
```

The end date can be too early. The start can be too late, because the TTL is too short. In both cases the window contains no rows. An empty window is a normal result for Feast, not an error.

## Step by step

### 1. Prepare a project

From this lesson's folder, combine the data from Day 42 with the correct definitions and today's scripts:

```bash
cp -r ../day-42-feast-feature-view/start ~/online-practice
cp ../day-42-feast-feature-view/solution/features.py ~/online-practice/
cp solution/* ~/online-practice/
cd ~/online-practice
python make_transactions.py
```

The data covers 1 to 9 January **2024**. Open `features.py` and change the TTL to ten years. Step 6 explains why:

```diff
-    ttl=timedelta(days=365),
+    ttl=timedelta(days=3650),
```

```bash
feast apply
```

### 2. Read the load script

[`solution/materialize.sh`](solution/materialize.sh):

```bash
END_DATE="${1:-$(date -u +%Y-%m-%dT%H:%M:%S)}"
feast materialize-incremental "$END_DATE"
```

- `$1` is the first argument, so you can give a date.
- `:-` means "if there is no argument, use this instead".
- `date -u +...` prints the current time in **UTC**, the world's reference time. This avoids mistakes between time zones.

### 3. Reproduce the empty load

In the lab, the script had a fixed end date from before the data began. My notes do not record the exact date. Let us use the last day of 2023:

```bash
bash materialize.sh 2023-12-31T00:00:00
```

```text
Materializing 1 feature views to 2023-12-31 00:00:00+00:00 into the sqlite online store.

customer_transaction_features from 2016-12-28 01:23:19+00:00 to 2023-12-31 00:00:00+00:00:
```

No error. But the second line tells you everything: the window is from 2016 to the end of 2023, and the first payment is from January 2024. (I ran this in December 2026, so "now minus ten years" is December 2016.)

### 4. Read the features back

[`solution/fetch_features.py`](solution/fetch_features.py) does what a live service would do:

```python
customers = [{"customer_id": i} for i in range(1, 6)]
store = FeatureStore(repo_path=".")
result = store.get_online_features(features=FEATURES, entity_rows=customers)
```

There is no date here. You ask "what is it now?", so you give only the customers.

```bash
python fetch_features.py
cat online_features.json
```

The file is spread over many lines. In short, it says:

```json
{"customer_id": [1, 2, 3, 4, 5], "amount": [null, null, null, null, null]}
```

`null` means "no value". Again there is no error.

### 5. Correct the end date

In the lab, I set the end date to `2025-01-01T00:00:00`, which is after all the data. The script here uses the current time when you give no date:

```bash
bash materialize.sh
python fetch_features.py
cat online_features.json
```

Two of the lists in the file:

```json
"amount": [3305.340087890625, 3584.75, 561.8599853515625, 2216.590087890625, 435.19000244140625],
"hour": [19, 9, 19, 7, 23]
```

Customer 1 has four payments in the data. The online store returned 3305.34, which is the latest one.

The long decimals are normal. `Float32` cannot store 3305.34 exactly, so it stores the nearest value it can.

### 6. The TTL surprise

Why did we need ten years? Try the original 365 days with a clean start:

```bash
rm data/registry.db data/online_store.db
```

Set the TTL back to `days=365` in `features.py`, then:

```bash
feast apply
bash materialize.sh
python fetch_features.py
```

```text
customer_transaction_features from 2025-12-26 01:27:21+00:00 to 2026-12-26 01:27:16+00:00:
```

All values are `null` again, although the end date is right. The window starts at **now minus one year**, and the data is older.

This surprised me. I expected the first load to start at the **end date** minus the TTL. It starts at **today** minus the TTL. So old practice data that worked last year can stop loading this year, with no change to the code. This is probably why the lab used ten years.

## Break it on purpose

Now the most dangerous case: an end date in the future.

1. Clean up as in step 6, and set the TTL to 3650 days again. Then `feast apply`.
2. Our data ends on 9 January 2024. Load it with an end date almost a year later: `bash materialize.sh 2025-01-01T00:00:00`
3. A new payment arrives, dated 1 June 2024. Save this as `add_payment.py` and run it:

```python
import pandas as pd

if __name__ == "__main__":
    path = "data/transactions.parquet"
    df = pd.read_parquet(path)
    new = df[df["customer_id"] == 1].tail(1).copy()
    new["amount"] = 9999.0
    new["amount"] = new["amount"].astype("float32")
    new["event_timestamp"] = pd.Timestamp("2024-06-01", tz="UTC")
    pd.concat([df, new]).to_parquet(path)
```

4. Load again, one day further: `bash materialize.sh 2025-01-02T00:00:00`

```text
customer_transaction_features from 2025-01-01 00:00:00+00:00 to 2025-01-02 00:00:00+00:00:
```

Customer 1 still shows 3305.34. The window starts at the watermark, 1 January 2025, so the June payment was **skipped**. It would be skipped by every later run as well.

To repair it, use the other command, which takes both dates and ignores the watermark:

```bash
feast materialize 2024-01-01T00:00:00 2025-01-02T00:00:00
```

Now customer 1 shows 9999.0.

### All the silent cases together

None of these gives an error. The [tests](../../tests/test_feast.py) reproduce each one:

| Cause | Result |
|---|---|
| End date before the data | Nothing loaded |
| TTL too short for old data | Nothing loaded |
| End date in the future | Later rows with earlier dates are **skipped** |
| Unknown customer | `null` returned (`None` in Python) |

## Common mistakes

| Mistake | What to do |
|---|---|
| Trusting "no error" | Read the window that Feast prints, then read a value back |
| Using a far future date "to be safe" | Use the current time |
| Changing the source data and expecting new values | Load again. The online store is a copy |
| Putting a script without a guard in the Feast folder | See the next section |

## In real projects

- **`feast apply` runs every Python file in the folder.** I tested it with a file that only raises an error, and `feast apply` failed with that error. Put scripts behind `if __name__ == "__main__":`, which means "only when this file is started directly", or keep them in another folder.
- **Raise an alarm when a load writes zero rows**, or when the newest value is too old. Feast will not do it for you.
- **Decide what the model does with `None`.** Replacing it with 0 invents a fact: "this customer has paid 0" is different from "we do not know".
- **Run the load on a schedule**, more often than your values go out of date. [Day 90](../../10-orchestration-k8s/day-90-argo-cronworkflow/) shows a scheduler.

## Check your understanding

<details>
<summary>1. The load finished with no error. What two things do you check?</summary>

The window in the output (does it include the dates of your data?), and a real value read back for a customer you know.
</details>

<details>
<summary>2. You ran the load yesterday with the end date 1 January 2030. What happens with today's data?</summary>

It is not loaded. The watermark is in 2030, so Feast thinks that today is already covered. Repair it with `feast materialize START END`, and use the current time from now on.
</details>

<details>
<summary>3. Why does <code>get_online_features</code> need no date, but <code>get_historical_features</code> does?</summary>

The online store has only the latest value, so there is one possible answer. The offline store has the whole history, so you must say which moment you mean.
</details>

## Exercises

1. Ask for customer 999 in `fetch_features.py`. How could a live service tell "unknown customer" from "load failed"?
2. Write a check that reads `online_features.json` and exits with an error if all amounts are `null`. Add it to the end of `materialize.sh`.
3. Run `feast feature-views describe customer_transaction_features` and find the watermark.

## Summary

The online store holds the latest value for each customer, and `materialize` fills it. Feast loads a window that ends at your date and starts at the last watermark, or at now minus the TTL on the first run. An empty window is not an error, so always read a value back.

**Next:** [Day 44](../day-44-vault-secrets/) moves on to the second problem of this module: where to keep a password.
