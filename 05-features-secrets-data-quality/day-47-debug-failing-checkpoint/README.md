# Day 47: Debug a Failing Great Expectations Checkpoint

**Time:** 35 minutes · **Tools:** Great Expectations, pandas

## What you will learn

- How to read a failed data check and find the exact cause
- The difference between data that has changed and data that is broken
- How to widen a rule without making it useless
- How one missing minus sign turns a small fix into a much worse rule

## The problem

On [Day 46](../day-46-data-quality-expectations/) the team wrote four rules for payment data. They were tested on a clean, prepared file, and everything passed.

Then the check ran for the first time on a week of **real** payments, and it failed.

Now there is pressure. Training is waiting, and somebody says: "Remove the rule, it is blocking us." But the rule may have caught a real problem. You need to find out:

1. Which rule failed, and on which values?
2. Is the data wrong, or is the rule wrong?
3. What is the smallest change that solves it?

The task is finished when the check passes on the real week, and all four rules are still there.

## Theory

### A failed check is a question

A rule and the data disagree. That is all you know. The check cannot tell you which of them is right.

| | The data is wrong | The rule is wrong |
|---|---|---|
| Example | A bug writes the hour as 25 | Nobody thought of refunds |
| Name | **Broken data** | The world, or our knowledge of it, **changed** |
| Repair | At the source, by the team that produces the data | In the rule |
| If you choose wrong | You accept bad data from now on | You block good data every night |

Think of a smoke alarm. It rings: there may be a fire, or somebody made toast. You do not start by removing the battery.

### Data drift

**Data drift** means that real data slowly moves away from the data you had before. Customers spend more in December. A new country is added. A new kind of payment appears.

Drift is not an error. The new data is correct, only different. But a model trained on the old data may do worse, so you want to know about it. Broken data is different: it was never true.

To tell them apart, look at the values and ask whether they **could** be real:

- Hour 25 cannot exist. Broken.
- An amount of -347.22 could exist, if a shop returned the money.

"Could exist" is not yet proof. It tells you whom to ask.

### Reading a validation report

A report has three levels. Go through them in this order:

1. **Which** expectation failed? Here: one of four.
2. **How much** of the data is affected? One row in a million suggests a strange single case. 13% suggests a pattern.
3. **What** are the values? Look for something they share.

### Changing a rule

You have three choices:

| Choice | Effect |
|---|---|
| Delete the rule | The column is no longer checked at all |
| Widen the limit | New values are allowed, extreme ones are still caught |
| Allow exceptions with `mostly` | For example, `mostly=0.95` passes if 95% of the values are good |

Widening is usually right when the new values are correct. Choose a limit with a little room, but not so much that it catches nothing.

`mostly` fits when a few bad values are normal and harmless. It does not fit here, because it would accept **any** negative amount, even minus one million, as long as there are few of them.

## Step by step

### 1. Make a similar file

I cannot share the lab's data, but the report recorded the 12 unusual values. This script puts them into 92 rows of practice data, so you get the same result. Work in the `~/quality` folder from Day 46, and save it as `make_drifted.py`:

```python
import pandas as pd

df = pd.read_csv("transactions.csv").head(92)
df.loc[:11, "amount"] = [
    -347.22,
    -279.19,
    -268.55,
    -263.90,
    -244.81,
    -240.10,
    -218.07,
    -203.63,
    -200.62,
    -190.36,
    -168.75,
    -160.67,
]
df.to_csv("drifted.csv", index=False)
```

```bash
python make_drifted.py
```

### 2. Run the check

```bash
python check_transactions.py drifted.csv
```

```text
PASS expect_table_columns_to_match_set 
FAIL expect_column_values_to_be_between amount
     found: [-347.22, -279.19, -268.55, -263.9, -244.81, -240.1, -218.07, -203.63, -200.62, -190.36, -168.75, -160.67]
PASS expect_column_values_to_be_between hour
PASS expect_column_values_to_be_in_set is_fraud
```

In the lab I read the same facts on a **Data Docs** page, the web report of GX:

```text
amount: values must be greater than or equal to 0.0
12 unexpected values found. ≈13.04% of 92 total rows
-347.22, -279.19, -268.55, ...
```

### 3. Read the evidence

- **Which?** Only the rule for `amount`. Columns, hours and labels are fine, so the file as a whole is not damaged.
- **How much?** 12 of 92 rows, about 13%. That is not one accident.
- **What?** All are negative, and all are of an ordinary size: from -160 to -347.

This looks like money going back to customers: refunds. A damaged file would more likely contain random or impossible values.

### 4. Look at the rows themselves

The report shows one column. The rest of the row may explain more:

```bash
python -c "
import pandas as pd
df = pd.read_csv('drifted.csv')
print(df[df['amount'] < 0])
"
```

In our practice file the other columns mean nothing, because I made them up. In real data you would look for a common shop, a common day, or a common hour.

### 5. Widen the rule

```diff
-ExpectColumnValuesToBeBetween(column="amount", min_value=0.0)
+ExpectColumnValuesToBeBetween(column="amount", min_value=-1000.0)
```

The lowest value is about -347, so -1000 leaves room. An amount of -50,000 is still caught.

The script from Day 46 takes the limit as an option, so you do not have to edit it:

```bash
python check_transactions.py drifted.csv --min-amount -1000
echo "exit code: $?"
```

```text
PASS expect_table_columns_to_match_set 
PASS expect_column_values_to_be_between amount
PASS expect_column_values_to_be_between hour
PASS expect_column_values_to_be_in_set is_fraud
exit code: 0
```

### 6. Check that the rule still works

A widened rule must still reject something. Make a file with an impossible amount, and run the check with the new limit:

```bash
printf 'amount,hour,num_tx_past_day,is_fraud\n-50000,9,1,0\n' > extreme.csv
python check_transactions.py extreme.csv --min-amount -1000
```

It must fail. If it passed, you would have removed the rule without noticing.

## What went wrong for me

My first correction was `min_value=1000`. I had forgotten the minus sign.

It looks almost the same, but it says the opposite: "reject every payment under 1,000". The old rule refused 12 rows. Mine would have refused every ordinary small purchase as well. Try it on the **clean** file, which passed before:

```bash
python check_transactions.py transactions.csv --min-amount 1000
```

```text
FAIL expect_column_values_to_be_between amount
     found: [577.49, 111.21, 537.03, 814.62, 643.45, ...]
```

What I learned: after changing a rule, run it on the old good data too, not only on the new file. And read the rule aloud as a sentence: "the amount must be at least one thousand". That sounds wrong at once.

The [tests](../../tests/test_data_quality.py) cover both limits, including my missing minus sign.

## Common mistakes

| Mistake | Why it hurts |
|---|---|
| Deleting the rule to make the check pass | Nothing guards that column any more |
| Changing the limit before looking at the values | You may accept broken data for good |
| Setting a huge limit, such as -1,000,000 | The rule exists, but catches nothing |
| Testing only with the new file | You may have broken the case that worked |

## In real projects

- **I assumed that the negative amounts were refunds, and I never confirmed it.** The lab wanted the rule widened, so I widened it. In real work, ask the team that owns the data first. The answer might be "that is a bug, since Tuesday".
- **A wider rule also lets real mistakes through.** A purchase of 200 that was saved as -200 by accident now passes. A better contract has another column, such as `type`, and allows negative amounts only when the type is "refund".
- **Think about the model too, not only the check.** It has never seen a negative amount. Refunds may need to be left out, or handled separately.
- **Write down why you changed a rule**, in the commit message. In half a year, somebody will ask why the limit is -1000.

## Check your understanding

<details>
<summary>1. The check reports hours of 24 in 4% of the rows. Drift or broken data?</summary>

Broken, or at least a disagreement about the format. A clock goes from 0 to 23. Perhaps the source writes midnight as 24. Ask the owners and let them correct it, or convert it on purpose. Do not raise the limit to 24 without knowing.
</details>

<details>
<summary>2. Why is <code>mostly=0.8</code> a poor answer to this problem?</summary>

The check would pass, but it would accept any negative value, also impossible ones, as long as they are fewer than 20%. A limit of -1000 says much more clearly what is allowed.
</details>

<details>
<summary>3. Your colleague widened a rule, and the check is green. What do you ask?</summary>

What are the values, who confirmed that they are correct, does the old data still pass, and is there still something that the rule rejects?
</details>

## Exercises

1. Add one row with the amount -5000 to `drifted.csv`. Which limit would you choose now? Write down your reason.
2. Add a `type` column with "purchase" and "refund" to your data. In pandas, write a check that allows negative amounts only for refunds.
3. Calculate the smallest and largest amount in both files with `df["amount"].describe()`. How would you explain the difference to someone who is not technical?

## Summary

A failed check means that the rule and the data disagree. Look at which rule, how many rows and which values, and then ask the people who own the data. If the data is right, widen the rule a little, and prove that it still accepts the old data and still rejects nonsense.

**Next:** [Day 48](../day-48-blocking-ci-gate/) makes sure that nobody can go around the check.
