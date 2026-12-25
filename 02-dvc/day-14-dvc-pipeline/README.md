# Day 14: Create a DVC Pipeline for Data Processing

**Symptom:** the first stage works, then `dvc repro` cannot find a file.
**Root cause:** one missing letter in a filename.
**Tools:** DVC

## Problem

A two-stage pipeline had to clean the data, then split it into training and test sets.

## Root cause

```text
ERROR: failed to reproduce 'split_data': [Errno 2] No such file or directory:
'.../data/processed/clean_transaction.csv'
```

The first stage writes `clean_transactions.csv`. The second was waiting for `clean_transaction.csv`, without the `s`.

## Fix

```diff
   split_data:
     deps:
-      - data/processed/clean_transaction.csv
+      - data/processed/clean_transactions.csv
```

Full file: [`solution/dvc.yaml`](solution/dvc.yaml)

```mermaid
flowchart LR
  R["transactions.csv"] --> P["process_data"] --> C["clean_transactions.csv"] --> S["split_data"]
  S --> T["train.csv"] & E["test.csv"]
```

## Verify

```bash
dvc repro
dvc status      # Data and pipelines are up to date.
dvc dag         # draw the pipeline
```

The [tests](../../tests/test_dvc.py) run both the working pipeline and the broken filename.

## Lesson

DVC works out the order by matching one stage's output to another's input. A typo does not just lose a file; it removes the link between the stages.

## Production notes

*Added afterwards; not part of the lab.*

- Run `dvc dag` before a long job. A missing link is easy to see and takes seconds to check.
- List everything that affects a result under `deps`, including shared modules and config. DVC cannot notice changes to files it does not know about.
- Commit `dvc.lock` with `dvc.yaml`. It records the exact versions that produced the result.
