# Day 7: Package the Fraud-Detection Module

**Symptom:** the project does not build a wheel that meets the standard.
**Root cause:** incomplete or incorrect `pyproject.toml`.
**Tools:** setuptools, build

> The task is now called *Test and Package the Fraud-Detection Module*. The version I completed covered packaging only.

## Problem

The build had to produce `fraud_detection-0.1.0-*.whl` from the code in `src/fraud_detection/`. My notes do not record the original wrong values.

## Fix

```toml
[build-system]
requires = ["setuptools>=61.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "fraud_detection"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = ["scikit-learn", "pandas", "numpy"]
```

```bash
python3 -m build
```

Full file: [`solution/pyproject.toml`](solution/pyproject.toml)

## Verify

```bash
ls dist/
unzip -l dist/*.whl      # confirm the code is inside
```

A build can succeed and still leave out the code, so the [test](../../tests/test_foundations.py) also checks the wheel's contents.

## Lesson

`[build-system]` says how to build the package. `[project]` says what the package is. Once it is a wheel, training jobs and APIs can install the same code instead of copying files.

## Production notes

*Added afterwards; not part of the lab.*

- `fraud-detection` with a hyphen builds the **same wheel filename**, because build tools convert hyphens to underscores. The hyphen is the more common naming style on PyPI.
- Never rebuild different code under the same version. Raise the version for each release.
- Give a library loose dependency limits, and lock exact versions in the application that uses it ([Day 3](../day-03-uv-lockfile/)).
- Test the installed wheel in a clean environment, not just the source folder.
