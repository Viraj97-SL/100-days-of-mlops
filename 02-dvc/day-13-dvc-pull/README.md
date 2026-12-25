# Day 13: Pull DVC-Tracked Data from Remote

**Symptom:** `dvc pull` fails on a fresh clone.
**Root cause:** the storage credentials were missing or wrong.
**Tools:** DVC, SeaweedFS

## Problem

The repository had the pointer file, but not the data. The remote's address was right, but DVC could not log in. My notes do not record whether the credentials were missing or incorrect.

## Fix

The lab required the credentials in `.dvc/config`, which is tracked by Git. The better way is `--local`:

```bash
dvc remote modify --local s3 access_key_id "$ACCESS_KEY"
dvc remote modify --local s3 secret_access_key "$SECRET_KEY"
dvc pull
```

This writes to `.dvc/config.local`, which Git ignores. Example: [`solution/dvc-config.local.example.ini`](solution/dvc-config.local.example.ini)

## Verify

```bash
dvc status                  # the data matches the pointer
git status --porcelain      # config.local is not listed
```

I tested the `--local` version against a real SeaweedFS server. With a wrong secret the transfer failed. With the right one, `dvc pull` restored the file, and Git did not list `config.local`.

## Lesson

Cloning a repository gives you the code and the pointers. Getting the data needs separate access, which means you can share code without sharing data.

## Production notes

*Added afterwards; not part of the lab.*

- If a credential was ever committed, **replace it**. Deleting the line leaves it in the history.
- On cloud machines and in CI, use short-lived roles instead of saved keys. Give training jobs read-only access.
