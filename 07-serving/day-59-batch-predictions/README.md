# Day 59: Run Batch Predictions on a Dataset

**Time:** 35 minutes · **Tools:** pandas, scikit-learn

## What you will learn

- When to score a whole file instead of one request at a time
- Why scoring many rows together is so much faster
- How a model sees columns, and why their order can silently ruin the result
- How to write an output file safely

## The problem

Every night, the bank collects the day's transactions in a CSV file. Before the fraud team arrives in the morning, they want the same file with one extra column: `prediction`, containing 1 (check this one) or 0 (fine).

Nobody is waiting for a single answer, so a web server is the wrong tool. The team needs a script. The model and the input file exist, but the script between them does nothing yet.

The job is done when:

1. an output file exists, with all the original columns plus `prediction`
2. it has **the same number of rows** as the input
3. every value in `prediction` is the whole number 0 or 1, not a probability such as 0.69

There is a trap. The file is written by another team, and nothing promises that its columns will always be in the same order.

## Theory

### Online and batch

| | Online ([Day 57](../day-57-flask-api/)) | Batch (today) |
|---|---|---|
| Who starts it | A request, at any moment | A schedule, such as 02:00 every night |
| How much | One row | Thousands or millions |
| What matters | Answer in milliseconds | Finish before morning |
| If it fails | One customer is affected now | You can run it again |
| Needs a running server | Yes | No |

Batch is the simpler of the two. There is no port, no network and nothing to keep alive. If the answer can wait until tomorrow, choose batch.

It also has a cost: the predictions are as old as the last run. A payment at 09:00 is scored at 02:00 the next night, long after the money has gone.

### Why one big call is faster

You could loop over the rows and call `model.predict` for each one. Do not. Every call has a fixed cost: checking the input, converting it, visiting each tree. It is like driving to the supermarket once per item on your list.

I timed both with 2,000 rows and the practice model:

| Method | Time |
|---|---|
| One call with 2,000 rows | 0.025 seconds |
| 2,000 calls with one row each | 7.71 seconds |

The predictions are the same. Handing over the whole table at once is called **vectorised** work, and it is the reason batch jobs can score millions of rows.

### How a model sees your columns

People read a table by its headings. Many models do not. If you train on a plain grid of numbers, the model remembers only **positions**: "the first number, the second number, the third number".

```mermaid
flowchart LR
  subgraph T["Learned in training"]
    A["position 1 = amount"]
    B["position 2 = hour"]
    C["position 3 = recent transactions"]
  end
  subgraph F["File with another order"]
    X["position 1 = recent transactions"]
    Y["position 2 = amount"]
    Z["position 3 = hour"]
  end
  A -.- X
  B -.- Y
  C -.- Z
```

With the second file, the model believes that a customer with 5 recent transactions made a payment of 5, at hour 3200. This is nonsense, but it is three numbers, and three numbers are all the model asks for. It answers. There is **no error**.

The cure is to select columns by name. Then the order in the file does not matter.

## Step by step

### 1. Prepare

After [Set up once](../README.md#set-up-once), go to the practice folder and copy the solution there. Run this from the lesson's folder:

```bash
source ~/serving-env/bin/activate
cp solution/batch_predict.py ~/serving-practice/
cd ~/serving-practice
```

### 2. Read the script

Open `batch_predict.py`. It is also here: [`solution/batch_predict.py`](solution/batch_predict.py).

```python
FEATURES = ["amount", "hour", "num_tx_past_day"]
```

The columns the model needs, in the order used in training. Everything depends on this line.

```python
model = joblib.load(model_path)
df = pd.read_csv(input_csv)
```

Load the model once, and the file into a table (a pandas **DataFrame**).

```python
df["prediction"] = model.predict(df[FEATURES].to_numpy()).astype(int)
```

Read this line from the inside out:

- `df[FEATURES]` picks three columns **by name**, in our order. Extra columns are left out. If one is missing, pandas stops with a `KeyError`.
- `.to_numpy()` removes the names and gives the plain grid that this model was trained on.
- `model.predict(...)` returns one class label for each row. (`predict_proba` would return probabilities.)
- `.astype(int)` makes sure the labels are whole numbers.
- `df["prediction"] = ...` adds them as a new column, next to the original data.

```python
df.to_csv(output_csv, index=False)
```

`index=False` leaves out the row numbers that pandas would otherwise write as an extra column.

```python
main(*sys.argv[1:4])
```

`sys.argv` holds the words you typed on the command line. This passes the first three to `main`, so paths are not fixed in the code.

### 3. Run it

```bash
python batch_predict.py models/model.pkl data/test.csv predictions.csv
head -4 predictions.csv
```

```text
amount,hour,num_tx_past_day,is_fraud,prediction
1047.19,11,9,0,0
1194.67,21,1,0,0
3257.09,10,4,0,0
```

The practice file also has an `is_fraud` column, the true answer. Real nightly data would not. Notice that the extra column did no harm, because we choose columns by name.

### 4. Check the result

A script that ends without an error has not proved anything. Save this as `check.py`:

```python
import pandas as pd

before = pd.read_csv("data/test.csv")
after = pd.read_csv("predictions.csv")
assert len(before) == len(after), "rows were lost or added"
assert set(after["prediction"]) <= {0, 1}, "unexpected values"
print(len(after), "rows,", after["prediction"].sum(), "flagged as fraud")
```

`assert` stops the program if the condition is false. Run `python check.py`:

```text
40 rows, 6 flagged as fraud
```

The number of flagged rows is worth printing. If last night had 6 and tonight has 0 or 4,000, look before you send the file to anyone.

## Break it on purpose

This is the most important experiment in the lesson. Save it as `shuffle.py`:

```python
import joblib
import pandas as pd

FEATURES = ["amount", "hour", "num_tx_past_day"]
model = joblib.load("models/model.pkl")
df = pd.read_csv("data/test.csv")[["num_tx_past_day", "amount", "hour"]]  # another order

by_position = model.predict(df.to_numpy())
by_name = model.predict(df[FEATURES].to_numpy())
print("columns as they come:", by_position.sum(), "flagged")
print("columns by name:     ", by_name.sum(), "flagged")
```

```text
columns as they come: 0 flagged
columns by name:      6 flagged
```

It is the same data and the same model. In the wrong order, **every fraud case is missed**, and the script ends normally. The [tests](../../tests/test_serving.py) keep this result on record.

## What went wrong for me

My lab version passed the whole table to the model: `model.predict(df)`. It was accepted, because the lab's file happened to have exactly the right columns in the right order. It worked by luck. One new column would have stopped it, and one swapped column would have made it lie.

## Common mistakes

| Mistake | Result |
|---|---|
| Passing the whole table to the model | Wrong answers if the order changes, or an error if a column is added |
| Calling `predict` in a loop | Hundreds of times slower in the test above |
| Using `predict_proba` when labels were asked for | Decimals instead of 0 and 1 |
| Forgetting `index=False` | An extra column without a name |
| Overwriting the input file | You cannot run it again if something is wrong |

## In real projects

- **Train on a table with column names.** scikit-learn then remembers them, and refuses a wrong order: `ValueError: The feature names should match those that were passed during fit.` The lab's model was trained without names, so it cannot check.
- **Write to a temporary file, then rename it.** If the script crashes halfway, it leaves half a file that looks complete. Write to `predictions.csv.tmp`, and call `os.replace("predictions.csv.tmp", "predictions.csv")` as the last step. The final name then appears only when the work is finished.
- **Save the probability too.** If the team later wants to check only cases above 80%, you can change the limit without scoring everything again.
- **Read very large files in parts.** `pd.read_csv(path, chunksize=100_000)` gives you one part after another, so the file never has to fit in memory.
- **Record which model made the file**, for example in the file name.

## Check your understanding

<details>
<summary>1. Why does a wrong column order not cause an error?</summary>

A model trained on a plain grid knows positions, not names. Any three numbers are acceptable input.
</details>

<details>
<summary>2. The input has 10,000 rows and the output has 9,998. Is that acceptable if the model is good?</summary>

No. Two transactions were never checked, and nobody knows which. A batch job must account for every row.
</details>

<details>
<summary>3. A shop wants to stop fraud before the customer leaves the till. Batch or online?</summary>

Online. A nightly file is scored after the money has gone.
</details>

## Exercises

1. Change the script to write a temporary file and rename it at the end. Stop it with Ctrl+C before the rename, and look at the folder.
2. Add a `probability` column with `model.predict_proba(...)[:, 1]`. How many rows are between 0.4 and 0.6? Those are the ones where the model is unsure.
3. Train a model on `train[FEATURES]` without `.to_numpy()`, then predict with shuffled columns. Read the error.

## Summary

Batch scoring is the right choice when answers can wait. Give the model all rows in one call, choose the columns by name, and check the result, because the worst mistakes here do not raise an error.

**Next:** [Day 60](../day-60-bentoml/) lets a tool build the web server around your model.
