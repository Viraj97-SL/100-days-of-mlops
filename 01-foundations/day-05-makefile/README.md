# Day 5: Fix a Broken ML Workflow Makefile

**Symptom:** `make all` stops with `missing separator`.
**Root cause:** spaces instead of tabs, then a missing step in `all`.
**Tools:** GNU Make

## Problem

The Makefile needed six targets (`setup`, `data`, `train`, `test`, `clean`, `all`), and `make all` had to run the first four in order.

## Root cause

1. **`Makefile:9: *** missing separator. Stop.`** Recipe lines must start with a real tab. My editor had inserted spaces.
2. **A step was missing.** I had written `all: setup train test` and left out `data`. The targets were in the right order in the file, but Make uses the dependency list, not the file order.

## Fix

```diff
-all: setup train test
+all: setup data train test
```

Full file: [`solution/Makefile`](solution/Makefile)

## Verify

```bash
make -n all          # show the steps without running them
cat -A Makefile      # tabs appear as ^I
```

## Lesson

A Makefile describes dependencies, not a script to read from top to bottom. `.PHONY` matters here because `data` is also a real folder: without it, Make may decide the target is already done.

## Production notes

*Added afterwards; not part of the lab.*

- **`setup` creates a virtual environment that later steps ignore.** `data`, `train` and `test` use whichever `python` is on the path. Call `mlops-venv/bin/python` instead.
- **`make -j` breaks the order.** In a small test, `all: a b` with `-j2` finished `b` before `a`. Declare real dependencies, such as `train: data`.
- Make checks timestamps, not content. [DVC pipelines](../../02-dvc/day-14-dvc-pipeline/) check content.
