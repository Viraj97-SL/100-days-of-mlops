# Day 46: Author Data-Quality Expectations with Great Expectations

**Goal:** reject bad data before it reaches training.
**Tools:** Great Expectations, pandas

## Fix

| Rule | Expectation |
|---|---|
| Exactly four known columns | `ExpectTableColumnsToMatchSet` |
| `amount` is not negative | `ExpectColumnValuesToBeBetween` |
| `hour` is 0 to 23 | `ExpectColumnValuesToBeBetween` |
| `is_fraud` is 0 or 1 | `ExpectColumnValuesToBeInSet` |

The lab used a project folder with saved suites and an HTML report. [`solution/check_transactions.py`](solution/check_transactions.py) checks the same rules in one script:

```bash
python check_transactions.py transactions.csv
```

## Verify

The [tests](../../tests/test_data_quality.py) run good and bad files, and check that bad ones exit with an error.

## Lesson

Write down what the data **must** look like, and check it with code. An unwritten assumption is only noticed after the model goes wrong.

## Production notes

*Added afterwards; not part of the lab.*

- **These rules ignore missing values.** I tested it: a row with no `amount` passes all four. Add `ExpectColumnValuesToNotBeNull` for every required column.
- Also check the number of rows. An empty or half-delivered file can pass every rule about values.
- Set the bad rows aside for review instead of only stopping. Someone has to find out what happened.
