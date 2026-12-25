# Day 10: Initialize DVC in an Existing Git Repository

**Goal:** version datasets and models alongside code, without storing them in Git.
**Tools:** DVC, Git

## Fix

```bash
dvc init
git commit -m "Initialize DVC"
```

`dvc init` stages its own files, so no `git add` is needed.

| File | Purpose | In Git? |
|---|---|---|
| `.dvc/config` | Shared settings, such as where data is stored | Yes |
| `.dvc/config.local` | Your private settings, such as passwords | No |
| `.dvc/cache/` | The actual data files | No |
| `.dvcignore` | Files DVC should skip | Yes |

## Verify

```bash
git show --stat HEAD      # .dvc/config, .dvc/.gitignore, .dvcignore
dvc status
```

## Lesson

Git stores a small pointer file containing the data's hash. DVC stores the data. Committing the pointer ties a code version to an exact data version.

## Production notes

*Added afterwards; not part of the lab.*

- GitHub rejects files over 100 MB, and large files stay in the history of every clone.
- Initialising DVC does not back anything up. Data exists only on your machine until you add a remote and run `dvc push` ([Day 12](../day-12-dvc-remote-push/)).
