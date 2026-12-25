# Day 31: Fix a Broken Config-Driven Training Setup

**Symptom:** training fails although the Python code is correct.
**Root cause:** wrong values in the YAML config.
**Tools:** YAML, scikit-learn, MLflow

## Problem

The trainer reads everything from `train_config.yaml`: model settings, data path, target column and output path. My notes do not record which values were wrong.

## Fix

```yaml
model:
  type: RandomForestClassifier
  n_estimators: 100
  max_depth: 5
  random_state: 42
data:
  train_path: data/train.csv
  target_column: is_fraud
output:
  model_path: models/model.pkl
```

Full files: [`train_config.yaml`](solution/train_config.yaml), [`train.py`](solution/train.py)

## Verify

One run should appear in MLflow with the model's settings, and `models/model.pkl` should exist.

## Lesson

A config file is part of the program. It can have bugs too, and Python will not notice them until the value is used.

## Production notes

*Added afterwards; not part of the lab.*

- Check the whole config at startup, for example with Pydantic. A mistake then fails in a second, not after an hour of training.
- Allow only known model types, as `train.py` does. Never turn text from a config into code with `eval`.
- Save the config file with the run, so you know exactly what was used.
