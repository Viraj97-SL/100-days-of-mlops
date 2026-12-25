# Day 19: Complete a Production DVC Pipeline with SeaweedFS Remote

**Symptom:** `output 'data/processed/features.csv' does not exist`
**Root cause:** the pipeline expected a filename the script never writes.
**Tools:** DVC, Git, SeaweedFS

## Problem

Three of five stages existed and one had a wrong output path. The task was to fix it, add `train` and `evaluate`, push the data and tag the release.

```mermaid
flowchart LR
  D["data.csv"] --> I["ingest"]
  D --> V["validate"]
  D --> P["preprocess"] --> T["train"] --> E["evaluate"]
```

## What went wrong on the way

1. **Wrong indentation.** I had written `train:` at the left edge, which put it outside `stages:`.
2. **Wrong filename.** I had guessed `features.csv`:

```text
Preprocessed: 20 clean rows
ERROR: failed to reproduce 'preprocess': output 'data/processed/features.csv' does not exist
```

The script itself had worked. Looking at what it wrote, or at the script, gives the real name:

```bash
ls data/processed/
grep -n "to_csv" scripts/preprocess.py
```

## Fix

Use the real filename in both `preprocess` and `train`, then release:

```bash
dvc repro
dvc push
git add scripts/ dvc.yaml dvc.lock metrics.json reports/evaluation.json
git commit -m "Complete v1.0 pipeline"
git tag v1.0
```

Full file: [`solution/dvc.yaml`](solution/dvc.yaml). My notes end before the final filename, so `clean.csv` comes from [KodeKloud's published solution](https://github.com/kodekloudhub/100-days-of-mlops-solutions).

## Verify

The [tests](../../tests/test_dvc.py) run all five stages with stand-in scripts and confirm that `dvc status` reports no changes.

## Lesson

"Output does not exist" does not always mean the script failed. Here the script and the pipeline disagreed about a name. Read the script instead of guessing.

## Production notes

*Added afterwards; not part of the lab.*

- **Validation does not protect training.** No stage depends on `reports/validation.json`, so `preprocess` and `train` do not wait for it. Add the report to the `deps` of `preprocess`, and make `validate.py` exit with an error on bad data.
- Push the data before the Git tag, so a published release never points to missing data.
- Test a release from a fresh clone: `git checkout v1.0`, `dvc pull`, `dvc status`.
