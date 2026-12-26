# Day 41: Scaffold a Feast Feature Repository and Build a Training Set

**Time:** 45 minutes · **Tools:** Feast, pandas

## What you will learn

- What a feature is, and why teams keep features in a "feature store"
- How information from the future can leak into training data
- What a point-in-time join does, first in plain pandas and then in Feast
- How to create a Feast project and build a training set from it

## The problem

You train a fraud model. One of its inputs is each customer's average payment. In tests the model is excellent. In real use it is poor.

You look at one training row. It describes a payment made on **1 February**. The customer's average in that row is 901. But on 1 February their average was 11. It only rose to 901 in **March**, after the fraud had happened.

The script that built the training data took the latest average for each customer and copied it to every row. So the model learned from facts that did not exist yet. In real life nobody can give it next month's numbers.

The team wants to use a tool that prevents this: **Feast**. Your job is to:

- create a Feast project from its built-in example
- register the example's definitions
- finish a script that builds a training set, where every row holds only what was known at that moment
- save the result as a file

The example that comes with Feast is about delivery **drivers**, not payments. The idea is the same.

## Theory

### What is a feature?

A **feature** is one input to a model. For a payment, features could be the amount, the hour of the day, and how many payments the customer made in the past day.

The **label** is the answer you want the model to predict, such as "this was fraud".

Some features are already in your data. Others must be calculated, such as an average over 30 days. Those are the ones that cause trouble.

### Why have a feature store?

Imagine three people who each need "average payment in 30 days":

- The data scientist writes it in pandas for training.
- The engineer writes it again in another language for the live service.
- Another team writes a third version for a different model.

One of them includes refunds, and one does not. The model is trained on one number and used with another. This is called **training-serving skew**, and it gives no error. The model is a little wrong, every day.

A **feature store** is one shared place where a feature is defined once. Training and the live service both ask it for the value.

### The two halves of a feature store

| | Offline store | Online store |
|---|---|---|
| Holds | All values, past and present | Only the latest value for each customer |
| Used for | Building training data | Answering a live request |
| Question | "What was it on 1 February?" | "What is it now?" |
| Must be | Large | Fast |
| In this lesson | A Parquet file | Not used until [Day 43](../day-43-feast-online-store/) |

**Parquet** is a file format for tables. Unlike CSV, it remembers the type of each column.

A third part, the **registry**, holds the definitions: which features exist, their types, and where their data is. It holds no feature values.

### Leakage

**Data leakage** means that training data contains information the model will not have when it is used. Test scores look great, because the test data leaks in the same way. You only find out in production.

Time is the most common source. Look at one customer:

```mermaid
flowchart LR
  A["10 Jan: average is 11"] --> B["1 Feb: payment to predict"] --> C["10 Mar: average is 901"] --> D["1 Apr: payment to predict"]
```

For the February payment, the only honest value is 11.

### The point-in-time join

A **join** combines two tables by a shared column. Here the tables are:

- **events**: the moments you want to predict, such as "customer 1, on 1 February"
- **features**: values with a timestamp, such as "from 10 January, the average was 11"

A normal join matches only on the customer. A **point-in-time join** matches on the customer **and** the time: for each event, take the newest feature value that is not later than the event.

Think of an exam. You may use everything you learned before the exam started. You may not use the answer sheet that was published a week later.

### Time to live

Suppose the newest value before an event is two years old. Should you use it? Often not. A **time to live** (TTL) sets the maximum age. With a TTL of one day, a value older than one day counts as missing.

### Entity and entity rows

The thing that a feature describes is an **entity**: a customer, a driver, a shop. The column that identifies it, such as `driver_id`, is the **join key**.

To ask Feast for training data, you give it an **entity table** with one row per event: which driver, and when. Feast adds the feature columns.

## Step by step

### 1. See the leak in plain pandas

You need no feature store to understand the idea. Install the tools in a virtual environment:

```bash
pip install feast pandas
```

Save this as `leak.py`:

```python
import pandas as pd

features = pd.DataFrame(
    {
        "customer_id": [1, 1],
        "event_timestamp": pd.to_datetime(["2024-01-10", "2024-03-10"]),
        "amount": [11.0, 901.0],
    }
)
events = pd.DataFrame(
    {
        "customer_id": [1, 1],
        "event_timestamp": pd.to_datetime(["2024-02-01", "2024-04-01"]),
    }
)

latest = features.groupby("customer_id")["amount"].last().reset_index()
print("Plain join on the latest value:")
print(events.merge(latest, on="customer_id"))

print("Point-in-time join:")
print(pd.merge_asof(events, features, on="event_timestamp", by="customer_id"))
```

```bash
python leak.py
```

```text
Plain join on the latest value:
   customer_id event_timestamp  amount
0            1      2024-02-01   901.0
1            1      2024-04-01   901.0
Point-in-time join:
   customer_id event_timestamp  amount
0            1      2024-02-01    11.0
1            1      2024-04-01   901.0
```

The first table gives the February payment a value from March. The second does not. `merge_asof` means "merge as of this time". Feast does the same work, for many features and with the age limit.

### 2. Create a Feast project

```bash
feast init feature_repo
cd feature_repo/feature_repo
ls
```

`feast init` creates a folder with an example. The name appears twice: the outer folder is the project, the inner one holds the definitions. Run the Feast commands from the **inner** folder.

| File | Purpose |
|---|---|
| `feature_store.yaml` | Settings: project name, and where the registry and stores are |
| `feature_definitions.py` | The example features, written in Python |
| `data/driver_stats.parquet` | The example data. This is the offline store |

### 3. Register the definitions

```bash
feast apply
```

`apply` reads the Python files in the folder and writes what it finds to the registry. Part of the output:

```text
Created project feature_repo
Created entity driver
Created feature view driver_hourly_stats_fresh
Created feature view driver_hourly_stats
```

There is now a file `data/registry.db`. A **feature view** is a group of features that come from one source. You will write your own on [Day 42](../day-42-feast-feature-view/).

### 4. Read the script

The full file is [`solution/build_training_set.py`](solution/build_training_set.py). First, the features it asks for:

```python
FEATURES = [
    "driver_hourly_stats:conv_rate",
    "driver_hourly_stats:acc_rate",
    "driver_hourly_stats:avg_daily_trips",
]
```

Each name is `feature view:feature`. The view name is needed because two views may both have a `conv_rate`.

Next, the entity table:

```python
source = pd.read_parquet(f"{repo}/data/driver_stats.parquet")
entity_df = source[["driver_id", "event_timestamp"]].tail(20)
```

This takes the last 20 pairs of driver and time from the example data. In a real project this table comes from your labelled events, such as past payments that were checked for fraud.

Last, the point-in-time join:

```python
training = FeatureStore(repo_path=repo).get_historical_features(
    entity_df=entity_df, features=FEATURES
)
training.to_df().to_parquet(output)
```

- `repo_path` is the folder that contains `feature_store.yaml`.
- `get_historical_features` prepares the join. "Historical" is the clue: it uses the offline store.
- `.to_df()` runs it and returns a pandas table.

### 5. Run it

Go back to the folder where you ran `feast init`, and copy the script there:

```bash
cd ../..
python build_training_set.py feature_repo/feature_repo training.parquet
python -c "import pandas as pd; print(pd.read_parquet('training.parquet').head(3))"
```

```text
   driver_id           event_timestamp  conv_rate  acc_rate  avg_daily_trips
0       1001 2021-04-12 07:00:00+00:00   0.045119  0.009863              247
1       1003 2026-12-18 13:00:00+00:00   0.691643  0.969378              844
2       1001 2026-12-25 08:00:00+00:00   0.123758  0.540817              873
```

Your numbers and most of your dates will differ, because `feast init` creates new random data each time. You gave it two columns, and it returned three more.

### 6. Watch the time limit work

Save this as `edges.py` in the same folder. It asks for one normal event, one event five days in the future, and one driver who does not exist:

```python
import pandas as pd
from feast import FeatureStore

now = pd.Timestamp.now(tz="UTC").floor("h")
events = pd.DataFrame(
    {
        "driver_id": [1001, 1001, 9999],
        "event_timestamp": [
            now - pd.Timedelta(days=5),
            now + pd.Timedelta(days=5),
            now - pd.Timedelta(days=5),
        ],
        "label": [0, 1, 0],
    }
)
store = FeatureStore(repo_path="feature_repo/feature_repo")
training = store.get_historical_features(
    entity_df=events, features=["driver_hourly_stats:conv_rate"]
).to_df()
print(training)
```

```text
   driver_id           event_timestamp  label  conv_rate
0       1001 2026-12-31 01:00:00+00:00      1        NaN
1       9999 2026-12-21 01:00:00+00:00      0        NaN
2       1001 2026-12-21 01:00:00+00:00      0   0.186219
```

(I ran this on 26 December 2026.) Three things to notice:

- The example's TTL is one day. For the future event, the newest value is five days old, so Feast returns `NaN`, which means "missing".
- An unknown driver also gives `NaN`. There is **no error** in either case.
- The `label` column came through unchanged, and the rows are in a new order. This is why the label must be in the entity table, and not added later by row position.

### 7. The proof

The [tests](../../tests/test_feast.py) build this training set. A second test repeats the story from the start with Feast itself. It gives one customer an amount of 11 in January and 901 in March:

| Event date | Amount that Feast joined |
|---|---|
| 1 February | 11 |
| 1 April | 901 |

The February event does not see the March value.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Joining the latest value to old events | Test scores that are too good | Use a point-in-time join |
| Running `feast apply` in the outer folder | Feast cannot find `feature_store.yaml` | Go to the inner folder |
| Forgetting `feast apply` | The feature view is not in the registry | Apply after every change |
| Not counting missing values | Old or unknown rows are `NaN`, with no error | Check `training.isna().mean()` |

## In real projects

- **Set each timestamp to when the value became available**, not when the event happened. If Monday's numbers arrive on Tuesday, a Monday timestamp says you knew them a day early. That is leakage again, and Feast cannot detect it.
- **Share the registry.** Here it is a file on one laptop. A team needs one shared registry, updated by an automatic job, so that nobody overwrites it from their own machine.
- **Save the entity table and the version of the Feast code with the model.** With both, you can rebuild the training set later.
- Feast also has a web page that shows the registry. Start it with `feast ui`, after `feast apply`.

## Check your understanding

<details>
<summary>1. Why does a leaking model still get a good score on your test data?</summary>

Because the test data was built by the same script. It contains the same future information, so the model can use it there too. Only live use shows the difference.
</details>

<details>
<summary>2. A payment happened at 10:00. The customer's values were updated at 09:00 and 11:00. Which one does a point-in-time join use?</summary>

The one from 09:00. It is the newest value that is not later than the payment. The 11:00 value did not exist yet.
</details>

<details>
<summary>3. Your training set has 30% missing values in one feature. What could be the reasons?</summary>

The TTL may be too short, so older values are thrown away. The events may be older than the feature data. Or the IDs in the two tables may not match.
</details>

## Exercises

1. In `leak.py`, add an event on 5 January. What does the point-in-time join give it, and why is that right?
2. In `feature_definitions.py`, change the TTL of `driver_hourly_stats` from 1 day to 10 days. Run `feast apply` and `edges.py` again. What changes for the future event?

## Summary

A feature store defines each feature once, for training and for live use. When you build training data, each row may contain only what was known at that moment. A point-in-time join does this for you, and returns missing values, not errors, when it finds nothing.

**Next:** [Day 42](../day-42-feast-feature-view/) writes your own feature definitions.
