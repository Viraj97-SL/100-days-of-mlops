# Day 46: Author Data-Quality Expectations with Great Expectations

**Time:** 45 minutes · **Tools:** Great Expectations, pandas

## What you will learn

- What a data contract is, and why code alone cannot protect you from bad data
- How to turn a sentence such as "amounts are never negative" into an automatic check
- The words that Great Expectations uses: expectation, suite, batch, checkpoint
- What these checks do **not** see

## The problem

Every night, a file of payments arrives from another team, and the fraud model is trained on it. One night, the other team's program has a bug. Some payments arrive with the hour `25`, and some with a label of `2`.

Nothing crashes. Those are numbers, and training accepts numbers. The model is trained, saved and released. Three days later somebody asks why it has become so poor.

The team wants to find such rows **before** training starts. They have agreed on four rules for every file:

- It has exactly four columns: `amount`, `hour`, `num_tx_past_day`, `is_fraud`.
- `amount` is never negative.
- `hour` is an hour of the day.
- `is_fraud` is a yes-or-no answer.

At the moment the rules exist only as sentences. Your job is to write them as code, and run them against a file.

## Theory

### Data can be wrong while the code is right

You can test code: the same input gives the same output, today and tomorrow. Data is different. It changes every day, and people you have never met produce it.

Most problems with data give no error:

| Problem | Does the program crash? |
|---|---|
| A file is missing | Yes |
| The hour is 25 | No |
| Amounts are in cents, not euros | No |
| Half of the rows are missing | No |

The last three only make the model worse. This is called **silent failure**, and it is the reason for this lesson.

### A data contract

A **data contract** is an agreement between those who produce data and those who use it: these columns, these types, these limits.

A restaurant checks its deliveries at the back door. It does not wait until the fish is on a customer's plate. A contract tells the person at the door what to check.

A contract in a document is easily forgotten. A contract in code runs every time.

### Expectations

**Great Expectations** (GX for short) is a Python library for such checks. One rule is called an **expectation**, and its name reads like a sentence:

| Sentence | Expectation |
|---|---|
| Exactly these four columns | `ExpectTableColumnsToMatchSet` |
| `amount` is not negative | `ExpectColumnValuesToBeBetween` |
| `hour` is 0 to 23 | `ExpectColumnValuesToBeBetween` |
| `is_fraud` is 0 or 1 | `ExpectColumnValuesToBeInSet` |

You could write these checks yourself with a few `if` lines. The library gives you ready names, a report that shows the bad values, and a form that others can read.

### The other words you will meet

| Word | Meaning |
|---|---|
| **Suite** | A group of expectations. It is the contract |
| **Batch** | One set of data to check, such as tonight's file |
| **Validation** | Checking one batch against one suite |
| **Checkpoint** | A saved validation that you can run again by name |
| **Data Docs** | Web pages that GX builds from the results |

```mermaid
flowchart LR
  B["Batch: tonight's file"] --> V["Validation"]
  S["Suite: four rules"] --> V
  V -->|"all pass"| T["Training"]
  V -->|"one fails"| X["Stop and report"]
```

### Choosing limits

A good limit comes from the meaning of the data, not from what you saw last week. An hour is 0 to 23, because a day has 24 hours. If you say "0 to 21" because last week's file had no later payments, your check fails on the first late evening.

Leave a side open if there is no true limit. "Never negative" needs a minimum and no maximum.

## Step by step

### 1. Prepare

Use a new virtual environment ([Day 1](../../01-foundations/day-01-virtual-environments/)). From this lesson's folder:

```bash
pip install great_expectations pandas scikit-learn joblib
mkdir -p ~/quality && cp solution/check_transactions.py ~/quality/
python ../../practice/make_data.py ~/quality
cd ~/quality
cp data/train.csv transactions.csv
```

`make_data.py` creates made-up payments. It needs scikit-learn and joblib because it also trains small models for other lessons.

### 2. Read the script: the data

The lab used a full GX project, with saved suites and a web report. The script here, [`solution/check_transactions.py`](solution/check_transactions.py), checks the same rules in one file. It starts by giving the table to GX:

```python
context = gx.get_context(mode="ephemeral")
batch = (
    context.data_sources.add_pandas("transactions")
    .add_dataframe_asset("batch")
    .add_batch_definition_whole_dataframe("all")
    .get_batch({"dataframe": df})
)
```

- The **context** is GX's workspace. `ephemeral` means "in memory only", so no project folder is created.
- The next lines say: my data comes from pandas, it is one table, take all of it. GX can also read databases, so it wants these steps spelled out.

### 3. Read the script: the rules

```python
suite = gx.ExpectationSuite(
    name="fraud_schema",
    expectations=[
        gxe.ExpectTableColumnsToMatchSet(column_set=COLUMNS),
        gxe.ExpectColumnValuesToBeBetween(column="amount", min_value=min_amount),
        gxe.ExpectColumnValuesToBeBetween(column="hour", min_value=0, max_value=23),
        gxe.ExpectColumnValuesToBeInSet(column="is_fraud", value_set=[0, 1]),
    ],
)
return batch.validate(suite)
```

Compare each line with the team's sentences. The limits themselves are included, so 0 and 23 are both allowed. For `amount` there is no `max_value`, because the contract does not name one.

### 4. Read the script: the answer

```python
sys.exit(0 if result.success else 1)
```

A program ends with a number, its **exit code**. 0 means success, anything else means failure. This line is what lets another program react to the result. [Day 48](../day-48-blocking-ci-gate/) depends on it.

### 5. Check a good file

```bash
python check_transactions.py transactions.csv
echo "exit code: $?"
```

```text
PASS expect_table_columns_to_match_set 
PASS expect_column_values_to_be_between amount
PASS expect_column_values_to_be_between hour
PASS expect_column_values_to_be_in_set is_fraud
exit code: 0
```

GX also prints progress bars. They are not shown here. If they disturb you, add `2>/dev/null` to the command, but remember that this hides error messages too.

`$?` is the exit code of the last command.

### 6. Check a bad file

A check that has never failed is not proven. Create `bad.csv`:

```text
amount,hour,num_tx_past_day,is_fraud
10.5,9,1,0
-347.22,9,1,0
-279.19,14,2,0
3200,25,5,1
80,11,0,2
```

```bash
python check_transactions.py bad.csv
echo "exit code: $?"
```

```text
PASS expect_table_columns_to_match_set 
FAIL expect_column_values_to_be_between amount
     found: [-347.22, -279.19]
FAIL expect_column_values_to_be_between hour
     found: [25]
FAIL expect_column_values_to_be_in_set is_fraud
     found: [2]
exit code: 1
```

Two useful things: it checks **all** the rules instead of stopping at the first problem, and it shows you the values it found.

The [tests](../../tests/test_data_quality.py) run good and bad files like these, and check the exit codes.

## Break it on purpose

What can pass that should not? Create `missing.csv`, with no amount in its first row:

```text
amount,hour,num_tx_past_day,is_fraud
,9,1,0
10,9,1,0
```

And `empty.csv`, with column names and no rows at all:

```text
amount,hour,num_tx_past_day,is_fraud
```

```bash
python check_transactions.py missing.csv
python check_transactions.py empty.csv
```

I ran both. **Every rule passes, and the exit code is 0.**

These rules **ignore missing values**. They ask "is there a value outside the limits?", and an empty cell has no value. A file with no rows has no bad rows. This is not a bug in GX: "must be present" is a different rule, and nobody wrote it.

## Common mistakes

| Mistake | Fix |
|---|---|
| Believing that a range rule finds empty cells | Add `ExpectColumnValuesToNotBeNull` |
| Taking limits from last week's data | Take them from the meaning of the column |
| Testing only with good data | Keep one bad file for each rule |
| Printing "FAILED" but ending with exit code 0 | End with `sys.exit(1)` |

## In real projects

- **Add a "not null" rule for every column that must be filled**, for the reason you have just seen.
- **Check the number of rows** too, for example with `ExpectTableRowCountToBeBetween`. A file that arrived half-finished can pass every rule about values.
- **Keep the suite in Git, next to the model's code.** When a rule changes, you can see who changed it, and why.
- **Set bad rows aside, do not only stop.** Save them to a separate place. Somebody has to find out what happened, and needs to see them.

## Check your understanding

<details>
<summary>1. Why is a wrong value often worse than a missing file?</summary>

A missing file stops the program, so you notice at once. A wrong value goes through, and the model becomes worse without any message.
</details>

<details>
<summary>2. A column is missing from the file. Which of the four rules reports it?</summary>

`ExpectTableColumnsToMatchSet`. It also fails when there is an extra column, because the contract says "exactly these".
</details>

<details>
<summary>3. A file with 0 rows passes. What rule is missing?</summary>

A rule about the number of rows. Rules about values have nothing to complain about when there are no values.
</details>

## Exercises

1. Copy the script and add `gxe.ExpectColumnValuesToNotBeNull(column="amount")`. Show that `missing.csv` now fails.
2. Add a row-count rule with a minimum of 1, so that `empty.csv` fails too.
3. Write the contract, in plain sentences, for a table that you know well. Which sentences can become expectations, and which cannot?

## Summary

Bad data rarely causes an error, so you must look for it. A data contract says what good data looks like, and expectations turn it into checks that run every time. The checks see only what you asked for, so also ask about empty cells and empty files.

**Next:** in [Day 47](../day-47-debug-failing-checkpoint/), real data fails a rule, and you must decide which of the two is wrong.
