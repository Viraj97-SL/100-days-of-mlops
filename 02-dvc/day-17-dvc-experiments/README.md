# Day 17: Run and Compare DVC Experiments

**Time:** 45 minutes · **Tools:** DVC

## What you will learn

- What an experiment is, and why Git commits are a poor place for failed ones
- How to run, compare and apply experiments with `dvc exp`
- Why your folder holds the **last** result and not the best one
- When a better score is only luck

## The problem

How many trees should the fraud model have? 50, 200 or 500? Nobody can work this out on paper. You have to try.

A colleague tried it with Git: change the number, run, commit, repeat. The history now contains 30 commits with names like "try 500", "try 200 again" and "revert". Another colleague did not commit at all, and lost the good result under the next run.

The team wants to try several settings, see them side by side, keep one, and leave the Git history clean.

You are done when you have run at least three values, compared them in one table, and put the one you chose into the project. **Applying** an experiment means that `params.yaml`, `metrics.json` and the model all match it.

## Theory

### What is an experiment?

An **experiment** is one run of the pipeline with one set of choices. To learn from it, you need the settings, the scores and the model, all from the same run. Yesterday you connected exactly these with `dvc.yaml` and `dvc.lock`.

### Where DVC keeps experiments

Each `dvc exp run` does this:

1. It writes your new value into `params.yaml`.
2. It runs the pipeline, and skips the stages that are not affected.
3. It saves the result as a Git commit that is **not on any branch**.
4. It gives the experiment a random name, such as `medal-areg`.

The third point is the trick. `git log` and `git branch` do not show these commits, so your history stays clean. But nothing is lost, because `dvc exp show` finds them. Think of a cook who writes trial recipes on loose cards and copies only the winner into the book.

```mermaid
flowchart LR
  M["commit on main"] --> A["experiment: 50 trees"]
  M --> B["experiment: 200 trees"]
  M --> C["experiment: 500 trees"]
  B -->|"dvc exp apply"| W["your folder"]
```

### The workspace is not the winner

**Workspace** is DVC's word for the files in your project folder at this moment. After each experiment, its results stay in the workspace. So after three runs, the workspace holds the **third**, whatever its score.

DVC does not choose for you. It cannot know whether you prefer the best F1 score, the smallest model or the fastest one.

### Is the best score really the best?

Change only the seed, the number that controls the "random" choices, and the score changes too, although nothing got better or worse. This is called **noise**. If two settings differ by less than the noise, the experiment does not tell you which is better.

There is a second trap. If you try 100 settings on the same rows and take the highest score, some of that score is luck: that setting fits these particular rows. So we use three parts of the data:

| Part | Used for | How often |
|---|---|---|
| Training set | The model learns from it | Always |
| **Validation set** | You compare settings on it | Many times |
| **Test set** | The final, honest check | Once, at the end |

Our `train.py` follows this rule. It takes a validation part out of `train.csv` and never opens `test.csv`.

## Step by step

You need the project from [Day 16](../day-16-dvc-metrics/), with everything committed, or the [catch-up block](../README.md#starting-in-the-middle).

### 1. Check that you start clean

```bash
cd ~/fraud-detection
source ml-env/bin/activate
git status --short
dvc status
```

The first command should print nothing, and the second `Data and pipelines are up to date.` The committed state, with 100 trees, is your **baseline**: the result that a new setting has to beat.

### 2. Run three experiments

```bash
dvc exp run --set-param n_estimators=50
dvc exp run --set-param n_estimators=200
dvc exp run --set-param n_estimators=500
```

`--set-param` (short: `-S`) changes the value in `params.yaml` for you. The output of one run:

```text
Reproducing experiment 'medal-areg'
Stage 'process_data' didn't change, skipping
Stage 'split_data' didn't change, skipping
Running stage 'train':
> python src/models/train.py
Trained 200 trees: {'accuracy': 0.8601, 'f1_score': 0.7534}

Ran experiment(s): medal-areg
Experiment results have been applied to your workspace.
```

Read the last line again. The results **have been applied to your workspace**. The names are random, so yours will be different.

### 3. Compare them

```bash
dvc exp show --only-changed --drop Created --sort-by f1_score --sort-order desc
```

- `--only-changed` hides columns that are the same everywhere, such as the hashes of the data. Without it, the table is very wide.
- `--drop Created` hides the time.
- `--sort-by` and `--sort-order desc` put the highest score first.

If the table opens in a viewer, press `q` to leave it.

```text
  Experiment                 accuracy   f1_score   n_estimators
 ───────────────────────────────────────────────────────────────
  workspace                     0.855     0.7444   500
  main                         0.8651     0.7558   100
  ├── a562c67 [medal-areg]     0.8601     0.7534   200
  ├── 2aafacf [world-boor]      0.855     0.7444   500
  └── 6cfee2c [bound-mina]     0.8524     0.7339   50
```

Two things to notice:

- **The workspace has 500 trees.** That is the last run, and it is not the best.
- The best experiment is `medal-areg` with 200 trees, but `main`, the baseline, is higher than all three.

### 4. Apply one

```bash
dvc exp apply medal-areg
cat params.yaml
dvc metrics show
```

Use the name from **your** table. The setting is now 200, and the scores match. The model came from the cache, so nothing was trained again.

### 5. Decide honestly

Compare with the last commit:

```bash
dvc metrics diff
```

```text
Path          Metric    HEAD    workspace    Change
metrics.json  accuracy  0.8651  0.8601       -0.005
metrics.json  f1_score  0.7558  0.7534       -0.0024
```

The best of the three is slightly worse than what we have. On 393 validation rows, a difference of 0.005 in accuracy is **two payments**. Is that a real difference, or noise? Test it. Save this as `~/seeds.py`, outside the project:

```python
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split

rows = pd.read_csv("data/processed/train.csv")
features = ["amount", "hour", "num_tx_past_day"]
for seed in range(1, 6):
    X_fit, X_val, y_fit, y_val = train_test_split(
        rows[features], rows["is_fraud"], test_size=0.25, random_state=seed
    )
    scores = {}
    for trees in (50, 100, 200, 500):
        model = RandomForestClassifier(n_estimators=trees, random_state=seed)
        guess = model.fit(X_fit, y_fit).predict(X_val)
        scores[trees] = round(f1_score(y_val, guess), 4)
    print(seed, scores)
```

Each seed divides the rows in a different way. Run it from the project folder with `python ~/seeds.py`:

| Seed | 50 trees | 100 trees | 200 trees | 500 trees |
|---|---|---|---|---|
| 1 | 0.7628 | 0.7558 | 0.7628 | 0.7628 |
| 2 | 0.7623 | 0.7534 | **0.7644** | 0.7534 |
| 3 | 0.8082 | 0.8097 | **0.8178** | 0.8163 |
| 4 | 0.8017 | 0.7915 | 0.8000 | **0.8052** |
| 5 | **0.7870** | 0.7814 | 0.7778 | 0.7757 |

The winner changes from row to row. And the difference between two *rows* (0.75 to 0.82) is much larger than the difference between two *columns*. For this data, the number of trees between 50 and 500 hardly matters. That is a real result, and a single table could not show it.

So we keep the baseline.

### 6. Go back to the baseline

```bash
git restore params.yaml metrics.json dvc.lock
dvc checkout
dvc status
```

Git restores the three small files, then DVC restores the model that belongs to them. Tomorrow's lesson is about this pair of steps.

If you **had** found a winner, you would commit it in place of this step:

```bash
git add params.yaml metrics.json dvc.lock
git commit -m "Use 200 trees"
```

## What went wrong for me

In the lab, the results were much further apart:

| Experiment | Trees | Accuracy | F1 score |
|---|---|---|---|
| `mopey-wort` | 50 | 0.9175 | 0.8975 |
| **`catty-kerf`** | **200** | **0.94** | **0.92** |
| `splay-repp` | 500 | 0.85 | 0.83 |

My workspace held `splay-repp`, the **worst** of the three, because I had run it last. If I had committed at that moment, I would have released the worst model.

Then I tried to apply the winner and pasted the command with its placeholder still inside:

```text
dvc exp apply <paste-your-experiment-name-here>
bash: syntax error near unexpected token `newline'
```

The message seems to have nothing to do with DVC, and that is correct: DVC never started. In Bash, `<` and `>` mean "read from a file" and "write to a file". Bash found `>` at the end of the line, expected a file name, and found nothing. In instructions, `<something>` means "replace this whole thing, **including the brackets**":

```bash
dvc exp apply catty-kerf
```

One more detail from that table: the row `main` showed `!` in place of scores. DVC prints `!` when a commit has no value to read. The baseline scores had never been committed, so I could not compare the winner with what we had before. That is why step 1 above asks for a clean, committed start.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Committing right after the last run | You save the last result, not the best | `dvc exp apply` first, then check `params.yaml` |
| Looking only at the experiments | You "promote" something worse than the baseline | Compare with the row of your branch too |
| Comparing on the test set | The final score is too good to be true | Use a validation set |
| Trusting one run | You choose luck | Repeat with several seeds |

## In real projects

- Experiments live only on your machine. Share one with `dvc exp push origin NAME`, or commit the winner.
- Write down **why** you chose a setting in the commit message. The numbers are in the files. The reason is only in your head.
- If two settings are equally good, take the cheaper one. A forest with 50 trees is smaller and answers faster than one with 500.
- When you have hundreds of runs or a whole team, a tracking server is more comfortable. [Module 3](../../03-mlflow/) introduces MLflow.

## Check your understanding

<details>
<summary>1. You run experiments with 50, 200 and 500 trees and then type <code>git commit -am "best model"</code>. Which model did you commit?</summary>

The one with 500 trees, because it ran last.
</details>

<details>
<summary>2. Experiment A has an F1 score of 0.812 and experiment B has 0.809. Which is better?</summary>

You cannot tell from one run. Repeat both with several seeds. If the winner changes from seed to seed, they are equally good for your purpose.
</details>

<details>
<summary>3. Why does <code>git log</code> not show the experiments?</summary>

They are stored as commits that belong to no branch. `git log` follows your branch.
</details>

## Exercises

1. Run two experiments with `n_estimators=1` and `n_estimators=3`. Is the difference from the baseline larger than the noise in the table above?
2. Turn an experiment into a branch with `dvc exp branch NAME try-200`, and look at it with `git log try-200`. Delete the branch with `git branch -D try-200`.
3. Delete one experiment with `dvc exp remove NAME`, and check with `dvc exp list` that it is gone.

## Summary

`dvc exp run` tries a setting without a commit on your branch, and `dvc exp show` puts all runs and the baseline in one table. The workspace holds the last run, so choose with your own eyes and use `dvc exp apply`. Before you believe a small difference, repeat it with other seeds.

**Next:** [Day 18](../day-18-data-branches/) keeps two versions of the data and moves between them.
