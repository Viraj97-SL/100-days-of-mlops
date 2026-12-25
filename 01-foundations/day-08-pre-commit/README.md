# Day 8: Fix a Broken pre-commit Configuration

**Symptom:** `pre-commit run --all-files` fails.
**Root cause:** an outdated repository address for Ruff.
**Tools:** pre-commit, Ruff, Black

## Problem

Five hooks had to run on every commit: `trailing-whitespace`, `end-of-file-fixer`, `check-yaml`, `ruff` and `black`. Each repository needed a pinned `rev`.

## What went wrong on the way

My first submission failed:

> The ruff-pre-commit URL must reference the astral-sh organisation — found 'https://github.com/charliermarsh/ruff-pre-commit'

Ruff moved from its author's personal account to the Astral organisation.

## Fix

```diff
-  - repo: https://github.com/charliermarsh/ruff-pre-commit
+  - repo: https://github.com/astral-sh/ruff-pre-commit
```

```bash
pre-commit autoupdate      # move the pins to current releases
pre-commit install         # run on every commit
pre-commit run --all-files
```

Full file: [`solution/.pre-commit-config.yaml`](solution/.pre-commit-config.yaml)

## Verify

I ran the five hooks on a deliberately messy file:

| Hook | First run | Second run |
|---|---|---|
| `trailing-whitespace` | Failed, fixed the file | Passed |
| `black` | Failed, fixed the file | Passed |
| `ruff` | Failed on an unused import | **Still failed** |

## Lesson

A hook that changes a file reports a failure, so running it again often passes. That is not true for every hook: without `--fix`, Ruff only reports the problem.

## Production notes

*Added afterwards; not part of the lab.*

- Add `args: [--fix]` to the Ruff hook to have it fix what it safely can.
- **Run the same hooks in CI.** Anyone can skip local hooks with `git commit --no-verify`.
- A fixed `rev` keeps results the same for everyone. Update it in its own pull request.
