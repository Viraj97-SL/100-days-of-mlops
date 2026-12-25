# Day 11: Track a Dataset with DVC

**Symptom:** a dataset was committed to Git by mistake.
**Root cause:** Git was tracking the file, so DVC could not take it over.
**Tools:** DVC, Git

## Fix

```bash
git rm --cached data/raw/transactions.csv      # stop tracking, keep the file
dvc add data/raw/transactions.csv
git add data/raw/transactions.csv.dvc data/raw/.gitignore
git commit -m "Track transactions dataset with DVC"
```

`--cached` is the important part. Plain `git rm` would also delete the file from disk.

## Verify

```bash
git ls-files data/     # only the .dvc pointer and .gitignore
ls data/raw/           # the CSV is still there
```

## Lesson

`dvc add` copies the data into its cache, writes a pointer file with the hash, and adds the original to `.gitignore` so Git cannot pick it up again.

## Production notes

*Added afterwards; not part of the lab.*

- **The data is still in Git's history.** I tested this: after these steps, `git show HEAD~1:data/raw/transactions.csv` still prints the file. This fixes future commits only.
- If the file contained personal data or secrets, rewrite the history with `git filter-repo`, have everyone re-clone, and replace any exposed credentials.
- Block it from happening again with the `check-added-large-files` pre-commit hook.
