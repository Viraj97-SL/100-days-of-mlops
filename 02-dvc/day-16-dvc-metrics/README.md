# Day 16: Track ML Metrics with DVC

**Symptom:** DVC does not recognise `metrics.json` as a metric.
**Root cause:** it was not declared under `metrics:`.
**Tools:** DVC

## Fix

```yaml
metrics:
  - metrics.json:
      cache: false
```

Full files: [`dvc.yaml`](solution/dvc.yaml), [`params.yaml`](solution/params.yaml)

## What went wrong on the way

1. **`Parameters 'n_estimators' are missing from 'params.yaml'`.** There was no `params.yaml` in the project folder.
2. **A YAML error.** I had written `-metrics.json:`. YAML needs a space after the dash.
3. **The same error again.** I had created `params.yaml` inside `.dvc/`, next to `config`. DVC looks for it next to `dvc.yaml`:

```bash
mv .dvc/params.yaml .
dvc repro
```

## Verify

```bash
dvc metrics show      # accuracy and f1_score
```

## Lesson

When the same error returns after a fix, check that the tool can see the fix. My file had the right contents in the wrong place.

`cache: false` leaves this small file for Git, so results appear in normal code review.

## Production notes

*Added afterwards; not part of the lab.*

- `dvc metrics diff main` compares the current branch with `main`. Use it in CI to show the change on a pull request.
- Record the data version and the size of the test set with the score. A score alone is hard to compare later.
