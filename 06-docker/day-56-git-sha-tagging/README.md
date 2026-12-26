# Day 56: Fix a Docker CI Pipeline with Git-SHA Tagging

**Symptom:** the build script does not finish.
**Root cause:** it used a variable that was never set.
**Tools:** Bash, Docker, Git

## Fix

The script saved the commit in `SHA`, but later used `$GIT_SHA`:

```diff
-docker tag ml-ci-app:latest localhost:5555/ml-ci-app:$GIT_SHA
+docker tag ml-ci-app:latest localhost:5555/ml-ci-app:$SHA
```

Full script: [`solution/build.sh`](solution/build.sh)

## What went wrong on the way

I fixed it the other way round, by renaming the variable to `GIT_SHA` everywhere. It worked, and the image was pushed as `55feae4`. The lab still rejected it, because its check looked for `SHA`.

## Verify

The [tests](../../tests/test_docker.py) run the whole script and confirm that the registry's tag is the current commit.

## Lesson

- A commit tag tells you exactly which code is running. `latest` does not.
- When fixing someone else's script, prefer the smallest change. Other things may rely on the existing names.

## Production notes

*Added afterwards; not part of the lab.*

- **The tag can be wrong.** With uncommitted changes, the image contains code that is not in that commit. The solution refuses to build in that case, and a test covers it.
- Use `set -euo pipefail`. The `-u` stops the script at an unset variable, which would have pointed straight at this bug.
- The tests run on the host, not in the image, so they can pass with different library versions. Run them inside the image as well.
