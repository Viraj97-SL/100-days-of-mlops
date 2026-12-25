# Day 17: Run and Compare DVC Experiments

**Goal:** try several settings, then keep the best without cluttering Git.
**Tools:** DVC

## Fix

```bash
dvc exp run --set-param n_estimators=50
dvc exp run --set-param n_estimators=200
dvc exp run --set-param n_estimators=500
dvc exp show --sort-by f1_score --sort-order desc
```

| Experiment | `n_estimators` | Accuracy | F1 |
|---|---|---|---|
| `mopey-wort` | 50 | 0.9175 | 0.8975 |
| **`catty-kerf`** | **200** | **0.94** | **0.92** |
| `splay-repp` | 500 | 0.85 | 0.83 |

```bash
dvc exp apply catty-kerf
```

## What went wrong on the way

I pasted the command with its placeholder still in it:

```text
$ dvc exp apply <paste-your-experiment-name-here>
bash: syntax error near unexpected token `newline'
```

Bash treats `<` and `>` as file redirection. Replace the whole placeholder, brackets included.

## Verify

After the runs, my workspace held 500 trees, which was the **worst** result. That is simply the last experiment that ran. Check after applying:

```bash
cat params.yaml       # n_estimators: 200
dvc metrics show
```

## Lesson

The workspace holds the latest experiment, not the best one. You must choose the winner yourself.

## Production notes

*Added afterwards; not part of the lab.*

- **Three runs are weak evidence.** Repeat with several random seeds before trusting a small difference.
- Choose settings on a validation set. Choosing on the test set makes the final score too optimistic.
- Experiments stay on your machine. Share one with `dvc exp push`, or commit the winner.
