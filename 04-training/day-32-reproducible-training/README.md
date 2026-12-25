# Day 32: Make a Training Script Reproducible (Seed Discipline)

**Symptom:** the same code and data give different scores each time.
**Root cause:** two random steps had no fixed seed.
**Tools:** scikit-learn

## Fix

```diff
-train_test_split(X, y, test_size=0.2)
+train_test_split(X, y, test_size=0.2, random_state=42)

-RandomForestClassifier(n_estimators=100, max_depth=5)
+RandomForestClassifier(n_estimators=100, max_depth=5, random_state=42)
```

Full file: [`solution/train.py`](solution/train.py)

## What went wrong on the way

My first attempt failed. I ran the lab's checking script from the wrong folder:

```text
bash: ./check_determinism.sh: No such file or directory
```

The file was in `fraud-detection/`, one level down. The lab ended with checks still failing, most likely because the reports were never created.

```bash
cd /root/code/fraud-detection
./check_determinism.sh
```

## Verify

The [tests](../../tests/test_training.py) compare two reports byte for byte, then remove each seed in turn. Removing **either one** brings the problem back.

## Lesson

Every random step needs its own seed. Fixing only the model still leaves a different data split each time.

## Production notes

*Added afterwards; not part of the lab.*

- A seed gives the same result only with the same library versions and similar hardware. Lock those as well ([Day 3](../../01-foundations/day-03-uv-lockfile/)).
- **A fixed seed can hide luck.** Try several seeds and report the spread before claiming one model is better.
- GPU training needs extra settings, such as `torch.use_deterministic_algorithms(True)`, and may run slower.
