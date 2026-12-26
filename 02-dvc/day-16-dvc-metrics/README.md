# Day 16: Track ML Metrics with DVC

**Time:** 40 minutes · **Tools:** DVC

## What you will learn

- What accuracy and F1 score measure, and why accuracy alone can fool you
- Why a score must be stored together with its model
- What `metrics:` and `cache: false` do
- How to compare the scores of two versions

## The problem

Yesterday ended with a strange situation. The model on your disk had 100 trees, and `metrics.json`, the file with the scores, described a model with 200 trees. Nobody had made an error. The training script wrote the file, but the pipeline was never told about it.

The team sees the same gap from another side. They run `dvc metrics show`, which should print the scores, and it prints nothing.

You are done when DVC treats `metrics.json` as a **metric**, `dvc metrics show` prints `accuracy` and `f1_score`, and the file itself is versioned by Git and not by the DVC cache.

## Theory

### Two scores for one model

A **metric** is a number that says how good a result is. Our script writes two:

**Accuracy** is the share of correct answers. It sounds like all you need, but think of real card payments, where perhaps 1 in 1,000 is fraud. A "model" that always says "not fraud" is right in 99.9% of the cases, and it never catches a thief.

So we look at the fraud cases separately:

- **Precision:** of all payments the model called fraud, how many really were?
- **Recall:** of all real frauds, how many did the model find?

**F1 score** combines the two into one number between 0 and 1. It is high only if **both** are high. The useless model above has an F1 score of 0.

### A score without its model is a rumour

"We reached 0.92" tells you nothing if you do not know which data, which code and which settings produced it. Take a score, a model and a settings file from three different runs, and each of them is correct, but together they are a lie.

DVC prevents this if you declare all of them. After a run, `dvc.lock` contains the hashes of the data, the code, the settings, the model **and** the metrics file. They belong together, and DVC restores them together.

### An output with a special label

`metrics.json` is something the stage produces, so it is an output. You could list it under `outs`. Then DVC would version it, but would not know that it contains scores. Writing it under `metrics:` says: "this is an output, **and** it contains numbers to show and compare".

### What `cache: false` means

By default, DVC moves an output into its cache and puts it on the ignore list of Git. That is right for a model of many megabytes. For `metrics.json` it is not what you want:

| | In the DVC cache (default) | `cache: false` |
|---|---|---|
| Who stores the content | DVC | **Git** |
| Visible in a pull request | Only a changed hash | The old and the new number |
| Needs `dvc pull` | Yes | No, it comes with the clone |
| Good for | Large or binary files | Small text files that people read |

DVC still writes the hash into `dvc.lock`, so it notices if the file is changed by hand.

```mermaid
flowchart LR
  T["train"] --> M["models/model.pkl"] --> C["DVC cache"]
  T --> J["metrics.json"] --> G["Git"]
```

## Step by step

You need the project from [Day 15](../day-15-dvc-params/), or the [catch-up block](../README.md#starting-in-the-middle).

### 1. See the starting point

```bash
cd ~/fraud-detection
source ml-env/bin/activate
cat params.yaml
dvc metrics show
```

The setting should be `n_estimators: 100`. The second command prints nothing. DVC does not search your folder for files that look like scores. You have to tell it.

### 2. Declare the metric

Open `dvc.yaml` and add three lines at the end of the `train` stage:

```yaml
    outs:
      - models/model.pkl
    metrics:
      - metrics.json:
          cache: false
```

Look at the punctuation:

- `metrics:` is on the same level as `outs:`.
- `- metrics.json:` begins with a dash **and a space**. The dash means "one entry of a list".
- The colon after `metrics.json` says that details follow. `cache: false` is one step further to the right, because it belongs to that file.

The complete files are [`solution/dvc.yaml`](solution/dvc.yaml) and [`solution/params.yaml`](solution/params.yaml).

### 3. Run it

```bash
dvc repro
```

```text
Running stage 'train':
> python src/models/train.py
Trained 100 trees: {'accuracy': 0.8651, 'f1_score': 0.7558}
Updating lock file 'dvc.lock'
```

The stage runs again, because its definition changed: it has a new output now.

### 4. Show the scores

```bash
dvc metrics show
```

```text
Path          accuracy    f1_score
metrics.json  0.8651      0.7558
```

What do they mean? The script keeps a quarter of the training rows aside, 393 payments, and asks the model about them. It is right in 87% of the cases. The F1 score is much lower, so the model is weaker on the fraud cases than the accuracy suggests.

### 5. Commit, and see who stores what

```bash
git add dvc.yaml dvc.lock metrics.json
git commit -m "Track the scores as a DVC metric"
dvc push
git ls-files
```

The list contains `metrics.json`, and does not contain `models/model.pkl`. That is the division from the theory part.

### 6. Compare two versions

Make the model worse on purpose:

```bash
echo "n_estimators: 10" > params.yaml
dvc repro
dvc metrics diff
```

```text
Path          Metric    HEAD    workspace    Change
metrics.json  accuracy  0.8651  0.8601       -0.005
metrics.json  f1_score  0.7558  0.7393       -0.0165
```

`git diff metrics.json` shows the same change as text, and so would a pull request on GitHub.

### 7. Repeat yesterday's surprise

```bash
echo "n_estimators: 100" > params.yaml
dvc repro
cat metrics.json
```

```text
Stage 'train' is cached - skipping run, checking out outputs
```

Again DVC skips the training and restores the result. But this time `metrics.json` shows `0.8651` and `0.7558`, the scores of the restored model. The model and its scores now travel together. `git status --short` prints nothing: you are exactly where the last commit was.

## What went wrong for me

It took me three attempts, and the first message was the same each time I came back to it.

**1. A missing file.**

```text
ERROR: failed to reproduce 'train': Parameters 'n_estimators' are missing from 'params.yaml'.
```

I looked for a key with a wrong name, as on Day 15. But there was no `params.yaml` in the project at all.

**2. A missing space.** I had written the new lines like this:

```yaml
    metrics:
      -metrics.json:
          cache: false
```

```text
'./dvc.yaml' validation failed.
expected a list, in stages -> train -> metrics, line 29, column 7
```

Without the space, `-metrics.json` is an ordinary name that begins with a dash, and not a list entry. DVC even said so: "expected a list".

**3. The right file in the wrong place.** I created `params.yaml`, ran the pipeline again, and got the first error once more. I checked the content, and it was perfect. The problem was the folder. I had created the file inside `.dvc/`, next to the file `config`, and DVC looks for it next to `dvc.yaml`:

```bash
mv .dvc/params.yaml .
```

What I learned: **when the same error comes back after a fix, first check whether the tool can see the fix.** `ls params.yaml` in the project folder would have told me in one second.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Listing the file under both `outs` and `metrics` | DVC reports the same output twice | Use `metrics` only |
| Leaving out `cache: false` | The file goes into the DVC cache, and reviewers see only a hash | Add it, and check that no `.gitignore` lists the file |
| Not committing `metrics.json` | A fresh clone has no scores, and DVC reports the file as deleted | With `cache: false`, Git is the only place where it is stored |
| Trusting accuracy when fraud is rare | A useless model looks excellent | Look at F1, precision and recall too |

A detail that surprised me while testing: when a stage has to run, DVC first **removes** its old outputs. If the run then fails, the old `metrics.json` is gone. That is honest, because the file would describe something that no longer exists. `git restore` and `dvc checkout` bring back the committed state.

## In real projects

- `dvc metrics diff main` compares your branch with `main`. Run it in CI and post the result on the pull request, so the reviewer sees the effect of a change and not only the code.
- Record the size of the test set with the score. An F1 score from 40 rows is much less certain than one from 40,000.
- Compare scores only if they come from the **same** test rows. If the data changed too, you do not know what caused the difference.

## Check your understanding

<details>
<summary>1. A model has 99% accuracy and an F1 score of 0. What is it probably doing?</summary>

It always answers "not fraud". It is right for the 99% of harmless payments and finds no fraud at all.
</details>

<details>
<summary>2. With <code>cache: false</code>, what happens if you forget <code>git add metrics.json</code>?</summary>

The scores exist only on your disk. `dvc push` does not upload them either, because they are not in the cache.
</details>

<details>
<summary>3. Why should <code>models/model.pkl</code> not have <code>cache: false</code>?</summary>

Then Git would have to store it: a new, large, binary copy for each training run. That is the problem from Day 10.
</details>

## Exercises

1. Write `-metrics.json:` without the space, and read the complete error. Then move `params.yaml` into `.dvc/` and read that one. Repair both.
2. Edit `metrics.json` by hand and change the F1 score to `0.99`. Run `dvc status`. What does DVC notice? Restore the file with `git restore metrics.json`.
3. Extend `train.py` so that it also writes `precision` and `recall` (scikit-learn has `precision_score` and `recall_score`). Does `dvc metrics show` need any change in `dvc.yaml`?

## Summary

A score has meaning only together with the data, code, settings and model behind it. Declaring `metrics.json` under `metrics:` ties it to the run, and `cache: false` leaves the small file to Git, where people can read the change. And if a fix does not change the error, check that the tool can see the fix.

**Next:** [Day 17](../day-17-dvc-experiments/) uses these scores to compare many settings.
