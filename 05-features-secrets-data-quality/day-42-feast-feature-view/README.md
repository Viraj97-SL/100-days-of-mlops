# Day 42: Define a Feast Feature View (Entity + Field Schema)

**Time:** 40 minutes · **Tools:** Feast

## What you will learn

- The four parts of a Feast definition: source, entity, field and feature view
- Why the join key is the most important line in the file
- Why the label must not be served as a feature
- Why `feast apply` can succeed when the definition is wrong

## The problem

The fraud team has a table of card payments, `transactions.parquet`:

| Column | Type | Meaning |
|---|---|---|
| `customer_id` | whole number | Who paid |
| `amount` | decimal number | How much |
| `hour` | whole number | Hour of the day |
| `num_tx_past_day` | whole number | Payments by this customer in the past day |
| `is_fraud` | 0 or 1 | The answer the model must predict |
| `event_timestamp` | date and time | When it happened |

A teammate has started to describe this table to Feast, but stopped halfway. The draft:

- looks up customers by a column called `id`, which does not exist
- says that `amount` is text
- does not mention `hour` or `num_tx_past_day`

The trap is that Feast accepts this draft without any complaint. The trouble starts later, when someone tries to use it.

You are done when the definition matches the table: the right join key, and three features with the right types.

## Theory

### Describing data, not moving it

A Feast definition is a Python file, but it does not process anything. It is a **description**, like a card in a library catalogue. The card says what the book is called and on which shelf it stands. The book stays on the shelf.

If the card is wrong, writing it causes no problem. The problem comes when somebody goes to the shelf.

### The four parts

```mermaid
flowchart TD
  S["Source: where the data is"] --> V["Feature view"]
  E["Entity: who the data is about"] --> V
  F["Fields: which columns, which types"] --> V
```

| Part | Answers | In this lesson |
|---|---|---|
| **Source** | Where is the data, and which column holds the time? | `transactions.parquet`, `event_timestamp` |
| **Entity** | What do the features describe? | A customer |
| **Field** | What is one feature called, and what type is it? | `amount`, a decimal number |
| **Feature view** | Which features belong together? | All three |

### The entity and its join key

The entity has a **name** and a **join key**, and they are easy to confuse:

- `name="customer"` is a label for people. You can choose it freely.
- `join_keys=["customer_id"]` is the **exact name of a column** in your data.

Feast uses the join key to find rows. When a live service asks "features for customer 3", Feast searches `customer_id` for 3. If the join key names a column that is not there, nothing can be found.

### Types, and why they matter

Every field has a **type**, or `dtype`. Text and numbers look the same on a screen, but not to a program: the text `"10"` and the number `10` are different things.

| Feast type | Holds | Used for |
|---|---|---|
| `Float32` | Decimal numbers | `amount` |
| `Int64` | Whole numbers | `hour`, `num_tx_past_day` |
| `String` | Text | Names, categories |

The number at the end is the size in bits. The type should match the column in the data.

A list of fields with their types is called a **schema**.

### Why `is_fraud` is left out

`is_fraud` is a column in the table, so it is tempting to add it. But it is the **label**: the answer. When a new payment arrives, nobody knows yet whether it is fraud. That is why you have a model.

If the label is served as a feature, someone will train on it by accident. The model then learns "if `is_fraud` is 1, say fraud", which scores 100% and is useless.

### What `feast apply` does

`feast apply` reads the Python files in the folder, compares them with the registry, and writes the differences. It checks that your file is valid Python and that the parts fit together. It does **not** check that they match the data.

## Step by step

### 1. Copy the draft and create data

The [`start/`](start/) folder holds a broken draft that I wrote for practice, the Feast settings, and a script that makes data. From this lesson's folder:

```bash
pip install feast pandas
cp -r start ~/feast-practice
cd ~/feast-practice
python make_transactions.py
```

```text
   customer_id       amount  hour  num_tx_past_day  is_fraud           event_timestamp
0            1  3096.050049    23                6         0 2024-01-01 00:00:00+00:00
1            2  1756.069946    18                7         0 2024-01-01 01:00:00+00:00
2            3  3434.530029     7                7         1 2024-01-01 02:00:00+00:00
customer_id                      int64
amount                         float32
hour                             int64
num_tx_past_day                  int64
is_fraud                         int64
event_timestamp    datetime64[ns, UTC]
```

The second half is what you need. **Always look at the real columns and types before you write the definition.**

### 2. Apply the broken draft

Open `features.py`. You should be able to see the three mistakes. Now apply it as it is:

```bash
feast apply
```

```text
Applying changes for project fraud_detection
Created project fraud_detection
Created entity customer
Created feature view customer_transaction_features
```

Every line says "Created". Nothing warns you.

### 3. Try to use it

`materialize-incremental` loads values into the online store. [Day 43](../day-43-feast-online-store/) explains it. Here it is a quick way to make Feast open the data:

```bash
feast materialize-incremental 2024-02-01T00:00:00
```

It fails with a long traceback. Read the last line first:

```text
feast.errors.FeastJoinKeysDuringMaterialization: The DataFrame from
data/transactions.parquet being materialized must have at least {'id'}
columns present, but these were missing: {'id'}
```

So the wrong join key was accepted in step 2, and found only now. In a real team, "now" may be a job at 3 a.m., days after the change.

### 4. Correct the join key

```diff
-    join_keys=["id"],
+    join_keys=["customer_id"],
```

### 5. Correct the schema

```diff
-from feast.types import String
+from feast.types import Float32, Int64

-        Field(name="amount", dtype=String),
+        Field(name="amount", dtype=Float32),
+        Field(name="hour", dtype=Int64),
+        Field(name="num_tx_past_day", dtype=Int64),
```

### 6. Read the finished file

The full version is [`solution/features.py`](solution/features.py). The source:

```python
transactions = FileSource(
    path="data/transactions.parquet",
    timestamp_field="event_timestamp",
)
```

`timestamp_field` tells Feast which column holds the time. The point-in-time join from [Day 41](../day-41-feast-training-set/) depends on it.

The feature view puts everything together:

```python
customer_transaction_features = FeatureView(
    name="customer_transaction_features",
    entities=[customer],
    ttl=timedelta(days=365),
    schema=[...],
    source=transactions,
    online=True,
)
```

- `ttl` is the maximum age of a value. Older values count as missing.
- `online=True` allows these features to be loaded into the online store.

### 7. Apply again and read the difference

```bash
feast apply
```

Feast prints what changed. From my lab:

```text
Updated entity customer
        join_key: id -> customer_id
Updated feature view customer_transaction_features
        features: [name: "amount"
value_type: STRING
] -> [name: "amount"
value_type: FLOAT
, name: "hour"
value_type: INT64
, name: "num_tx_past_day"
value_type: INT64
]
```

The old value is on the left of the arrow, the new one on the right. Read this every time: it shows whether you changed what you meant to change, and nothing else.

You can also ask the registry what it holds now:

```bash
feast feature-views describe customer_transaction_features
```

## Break it on purpose

The wrong join key at least fails in the end. The wrong **type** may never fail. I corrected everything except `amount`, left it as `String`, loaded the data and read it back. (I used a TTL of ten years, because this data is from 2024. [Day 43](../day-43-feast-online-store/) explains why that is needed.)

```json
"amount": ["3305.34", "3584.75", "561.86", "2216.59", "435.19"]
```

Look at the quotes. These are **texts**, not numbers. `feast apply` succeeded, and so did the load. Feast converted every amount to text because the definition told it to. The model that receives them will fail, or worse, treat them as categories.

Other mistakes that `feast apply` accepted when I tried them:

| Mistake | `feast apply` | When loading |
|---|---|---|
| Join key that does not exist | Succeeds | Error |
| Feature name that is not a column (`hours`) | Succeeds | Error: `['hours'] not in index` |
| Wrong type | Succeeds | **Succeeds, with the wrong type** |
| Data file that does not exist | Succeeds | Error |

**`feast apply` succeeding does not mean that the definition is right.** The [tests](../../tests/test_feast.py) cover the join key case.

## Common mistakes

| Mistake | Why it hurts |
|---|---|
| Using the entity's name as the join key | The join key must be a real column name |
| Guessing types | Look at `df.dtypes` |
| Serving the label | The model learns the answer from the answer |
| Editing the file and forgetting `feast apply` | The registry still has the old version |

## In real projects

- **In an automatic check, run `feast apply` and then load a small sample.** The second step is what finds a wrong column. Also compare the types of the loaded values.
- **Treat a feature's name and type as a promise.** Models depend on them. If the meaning has to change, create a new version, such as `customer_transaction_features_v2`, and move the models over one by one.

## Check your understanding

<details>
<summary>1. What is the difference between <code>name="customer"</code> and <code>join_keys=["customer_id"]</code>?</summary>

The name is a label that you choose. The join key is the real column in the data that Feast uses to find rows.
</details>

<details>
<summary>2. Why can Feast not warn you about a wrong join key during <code>apply</code>?</summary>

`apply` compares your Python file with the registry. It does not compare the definition with the columns in the data. The data is read only when you load or join it.
</details>

<details>
<summary>3. A colleague wants to add <code>is_fraud</code> to the view, "so that training is easier". What do you say?</summary>

The label is unknown for a new payment, so it cannot be a live feature. For training, put the label in the entity table, next to the customer and the time, as on Day 41.
</details>

## Exercises

1. Change `hour` to `Float32` and apply it. Load the data as in step 3. Does anything fail? What does this tell you about types?
2. Rename the feature `hour` to `hour_of_day` in `features.py`. Find out what happens when you load.
3. Write a five-line script that reads the Parquet file and checks that every field in your definition is a real column.

## Summary

A feature view describes which features exist, whom they describe, and where the data is. The join key must be a real column, the types must match, and the label stays out. Feast does not check these against the data when you apply them, so load a sample and look at it.

**Next:** [Day 43](../day-43-feast-online-store/) loads the features for a live service.
