# Day 3: Fix a Broken uv Lockfile Specification

**Symptom:** `requirements.in` cannot be compiled into a valid lockfile.
**Root cause:** wrong packages or version limits that no release satisfies.
**Tools:** uv

## Problem

`requirements.in` had to list exactly `scikit-learn`, `mlflow`, `pandas` and `numpy`, each with a version limit that PyPI can satisfy. My notes do not record the original broken lines.

## Fix

```text
scikit-learn>=1.2.0
mlflow>=2.3.0
pandas>=2.0.0
numpy>=1.24.0
```

```bash
uv pip compile requirements.in -o requirements.txt
```

Full file: [`solution/requirements.in`](solution/requirements.in)

## Verify

I compiled this file again in December 2026. Four direct packages became 86 pinned packages, including mlflow 3.19.0 and pandas 3.1.2.

## Lesson

- `requirements.in` is what you ask for.
- `requirements.txt` is what you actually get, including dependencies of dependencies.

Commit both, and install from the second.

## Production notes

*Added afterwards; not part of the lab.*

- **The file has no upper limits.** `mlflow>=2.3.0` now resolves to version 3, a major upgrade. Use `mlflow>=2.3,<3` if the code needs version 2.
- Add `--generate-hashes` so an altered package is rejected at install time.
- Resolve for the deployment platform with `--python-version` and `--python-platform`. A lockfile made on a laptop may not suit the server.
- Check in CI that the lockfile still matches `requirements.in`.
