# Day 47: Debug a Failing Great Expectations Checkpoint

**Symptom:** a week of real data fails a check that clean data passed.
**Root cause:** the rule did not allow for negative amounts.
**Tools:** Great Expectations

## Root cause

The report showed the exact problem:

```text
amount: values must be greater than or equal to 0.0
12 unexpected values found. ≈13.04% of 92 total rows
-347.22, -279.19, -268.55, ...
```

## Fix

```diff
-ExpectColumnValuesToBeBetween(column="amount", min_value=0.0)
+ExpectColumnValuesToBeBetween(column="amount", min_value=-1000.0)
```

## What went wrong on the way

I first wrote `min_value=1000`, without the minus sign. That rejects every payment under 1,000, which is far stricter than the original rule.

## Verify

With the script from [Day 46](../day-46-data-quality-expectations/):

```bash
python check_transactions.py drifted.csv                       # fails
python check_transactions.py drifted.csv --min-amount -1000    # passes
```

The [tests](../../tests/test_data_quality.py) cover both, and my missing minus sign.

## Lesson

A failed check asks a question: is the **data** wrong, or is the **rule** wrong? Look at the values before changing anything.

## Production notes

*Added afterwards; not part of the lab.*

- **I assumed that negative amounts were refunds, and never confirmed it.** The lab wanted the rule widened. In real work, ask the team that owns the data first.
- A wider rule also lets real mistakes through. A better contract has a `type` column, and allows negative amounts only for refunds.
- Refunds may need different handling in the model as well, not just in the check.
