# Day 48: Enforce a Data-Quality Checkpoint as a Blocking CI Gate

**Symptom:** the CI job passes without checking any data.
**Root cause:** it installed the tool, but never ran it.
**Tools:** Gitea Actions, Great Expectations

## Fix

```yaml
- name: Run data quality gate
  run: python3 -m src.gx_run
```

Full file: [`solution/data-quality.yml`](solution/data-quality.yml). `src/gx_run.py` belongs to the lab and is not included. The script from [Day 46](../day-46-data-quality-expectations/) can do the same job.

## Verify

A gate is only proven when it blocks something. Push a bad row on a test branch, and check that the job fails.

## Lesson

A CI step fails only if its command returns an error code. Each of these turns a gate into decoration:

- `continue-on-error: true`
- `some-command || true`
- a script that prints "FAILED" but exits with 0

## Production notes

*Added afterwards; not part of the lab.*

- A red job does not stop a merge on its own. Make it a **required check** in branch protection, as on Day 84.
- This checks the data stored in the repository. Run the same check on live data, just before training.
- Pin the version of Great Expectations, so a new release cannot break every pull request.
