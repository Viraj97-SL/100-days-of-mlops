# Day 18: Version Datasets and Models Across Git Branches

**Symptom:** `v1.0 and v2-improved record the same dataset hash`
**Root cause:** the new data was never recorded in the pointer file.
**Tools:** DVC, Git

## Problem

Tag the current state as `v1.0`, train on a newer dataset in a branch, then switch back and restore the original data.

## Root cause

My first attempt failed the check above. The `v2-improved` branch still had the old pointer, so both versions referred to the same data. My notes do not show which step I missed: copying the file, running `dvc add`, or committing the pointer.

## Fix

```bash
git tag v1.0
git checkout -b v2-improved
cp data/raw/transactions_v2.csv data/raw/transactions.csv
dvc add data/raw/transactions.csv
dvc repro
git add data/raw/transactions.csv.dvc dvc.lock metrics.json
git commit -m "Track v2 dataset"

git checkout main      # restores the pointer
dvc checkout           # restores the data
```

## Verify

```bash
git diff v1.0 v2-improved -- data/raw/transactions.csv.dvc      # must not be empty
```

The [tests](../../tests/test_dvc.py) confirm that the old data returns only after `dvc checkout`.

## Lesson

Switching versions takes two steps. Git changes the pointer, then DVC changes the data to match. Doing only the first leaves old code with new data.

## Production notes

*Added afterwards; not part of the lab.*

- **Avoid `git add .` here.** I tested it: it commits `transactions_v2.csv` straight into Git, which is what [Day 11](../day-11-track-dataset/) set out to prevent.
- `dvc install` adds a Git hook that runs `dvc checkout` when you switch branches.
- A tag can still be moved or deleted. Protect release tags on the server.
- Run `dvc push` for every version you may need again. `dvc gc` can delete unused data from the local cache.
