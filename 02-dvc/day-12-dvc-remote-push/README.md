# Day 12: Fix a Broken DVC Remote and Push to SeaweedFS

**Symptom:** `dvc push` fails.
**Root cause:** the remote's bucket, address or default setting was wrong.
**Tools:** DVC, SeaweedFS (S3-compatible storage)

## Problem

The remote named `s3` had to use the `dvc-storage` bucket, the correct server address, and be the default. My notes do not record which values were wrong.

## Fix

```ini
[core]
    remote = s3
['remote "s3"']
    url = s3://dvc-storage
    endpointurl = http://localhost:8333
```

```bash
dvc push
```

Full file: [`solution/dvc-config.ini`](solution/dvc-config.ini), which goes in `.dvc/config`. The lab kept the credentials in this file too. I left them out; [Day 13](../day-13-dvc-pull/) shows a safer place.

## Verify

I repeated this against a real SeaweedFS 4.59 server and `dvc push` uploaded the file. In the lab, objects appear in the bucket under `files/md5/`.

## Lesson

`endpointurl` lets S3 tools talk to any compatible server, not just AWS.

Files in the bucket are named by their hash, not their original name. Identical files are therefore stored once.

## Production notes

*Added afterwards; not part of the lab.*

- `git push` and `dvc push` are separate. If you forget the second, teammates get pointers to data that does not exist. `dvc install` adds a Git hook that runs it for you.
- Use HTTPS for any server that is not on your own machine.
- Turn on bucket versioning, and limit who can delete.
