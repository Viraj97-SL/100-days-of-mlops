# Day 4: Create a Standard ML Project Structure

**Symptom:** a project does not match the team's folder layout.
**Root cause:** folders with slightly wrong names, plus missing files.
**Tools:** Bash

> KodeKloud has since replaced this task with *Add a .gitignore and Untrack Committed Artifacts*. This page covers the version I completed.

## Problem

The project needed standard folders for data, models, notebooks, source, tests and configs, with an `__init__.py` in every folder under `src/`.

## Fix

```bash
mkdir -p data/raw data/processed models notebooks tests configs
mkdir -p src/data src/features src/models src/utils
touch src/{data,features,models,utils}/__init__.py
printf 'scikit-learn\npandas\nnumpy\nmlflow\n' > requirements.txt
echo "# fraud-detection" > README.md
```

## What went wrong on the way

Creating the correct folders was not enough. The project already had `src/feature` and `src/util`, so I ended up with both singular and plural versions. I removed the wrong ones:

```bash
rm -rf src/feature src/util
```

## Verify

```bash
find . -type d -not -path './.git*' | sort
```

## Lesson

`mkdir -p` adds what is missing but never removes what is wrong. Compare the result with the target, not just the command's exit code.

## Production notes

*Added afterwards; not part of the lab.*

- Look inside a folder before `rm -rf`. If it holds code, use `git mv src/feature src/features` to keep the files and their history.
- Git does not store empty folders. Add a `.gitkeep` file to keep them.
- Treat `data/raw/` as read-only, and write results to `data/processed/`.
- Create this layout from a template instead of by hand, as in [Day 9](../day-09-cookiecutter/).
