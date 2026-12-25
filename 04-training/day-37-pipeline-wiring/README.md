# Day 37: Fix a Four-Stage Training Pipeline's Inter-Stage Wiring

**Symptom:** the pipeline reports success, but skips its own cleaning and features.
**Root cause:** two stages read the wrong input file.
**Tools:** pandas, scikit-learn, MLflow

## Root cause

```mermaid
flowchart LR
  R["raw"] --> P["preprocess"] --> C["processed"] --> F["featurize"] --> X["features"] --> T["train"] --> E["evaluate"]
  R -.->|"bug 1"| F
  C -.->|"bug 2"| T
```

Every file existed, so nothing failed. The model was simply trained on the wrong data.

## Fix

| Stage | Read | Should read |
|---|---|---|
| `featurize` | Raw data | Processed data |
| `train` | Processed data | Features |

I also completed the MLflow logging. My first try used `config["model"]["model_type"]`, but the key in the config was `type`.

The lab had one script per stage. I combined them into [`pipeline.py`](solution/pipeline.py) so the chain is easy to follow. The settings are in [`pipeline_config.yaml`](solution/pipeline_config.yaml).

## Verify

Compare row counts between stages:

```bash
wc -l data/raw/train.csv data/processed/train_clean.csv data/features/features.csv
```

The last two must match, and both must be smaller than the first. The [tests](../../tests/test_training.py) check this, then put bug 1 back: the pipeline still exits successfully.

## Lesson

An exit code of 0 means "nothing crashed", not "the result is right". Row counts and column names are cheap checks that catch this kind of bug.

## Production notes

*Added afterwards; not part of the lab.*

- Have each stage check its input, for example that `amount_log` exists before training.
- Pass outputs directly from one stage to the next where you can. Shared file paths are easy to mix up.
- A tool such as [DVC](../../02-dvc/day-14-dvc-pipeline/) makes these links visible.
