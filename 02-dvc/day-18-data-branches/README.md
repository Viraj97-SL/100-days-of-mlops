# Day 18: Version Datasets and Models Across Git Branches

**Time:** 45 minutes · **Tools:** DVC, Git

## What you will learn

- The difference between a branch and a tag
- How to keep two versions of a dataset, with a model for each
- Why switching versions takes **two** commands
- How to prove that two versions really are different

## The problem

The fraud model is in use, and everyone trusts it. Now the data team delivers a larger dataset, `transactions_v2.csv`. It might give a better model, or it might contain a mistake. You want to try it without losing what works.

In detail:

1. Give the current state a permanent name, `v1.0`.
2. On a separate branch, `v2-improved`, replace the data, run the pipeline and commit.
3. Go back to `main`, and get the **original** data back on your disk.

You are done when the pointer file contains one hash in `v1.0` and a different one in `v2-improved`, and your folder holds the original data again.

When I did this in the lab, my first attempt was rejected with one sentence: *v1.0 and v2-improved record the same dataset hash.* I had made a branch for the new data that did not contain the new data.

## Theory

### Branches move, tags stay

Both are names for a commit:

| | Branch | Tag |
|---|---|---|
| Points to | The newest commit of a line of work | One fixed commit |
| Moves when you commit? | Yes | No |
| Use it for | Work in progress | "This is what we released" |
| Example | `v2-improved` | `v1.0` |

A branch is like a bookmark that you move as you read. A tag is a note in the margin: it stays at its page.

### What Git switches, and what it does not

When you type `git checkout main`, Git replaces every file that it **tracks** with the version from `main`. That includes the pointer file `transactions.csv.dvc`.

But Git does not track `transactions.csv`. You told it on Day 11 to ignore that file. So Git leaves it exactly as it is.

```mermaid
flowchart LR
  A["on v2-improved: pointer v2, data v2"] -->|"git checkout main"| B["pointer v1, data still v2"]
  B -->|"dvc checkout"| C["pointer v1, data v1"]
```

The state in the middle is dangerous: **old code and an old pointer, with new data**. Nothing crashes. If you train now, you get a model that matches no commit.

`dvc checkout` closes the gap. It reads the hashes in the pointers and in `dvc.lock`, takes the content from the cache, and puts it in your folder.

### Why this is fast and cheap

The cache stores each version under its own hash, side by side. The new data does not replace the old data. Going back means taking the other version from the cache, and it needs no download as long as the cache still has it.

### The chain of evidence

Here is what has to happen for a branch to contain new data:

1. The content of the file changes.
2. DVC calculates the new hash and writes it to the pointer file.
3. You add the pointer to Git and commit it.

If one link is missing, the branch still has the old pointer. The files on your disk look right, and the version in Git is wrong.

## Step by step

You need the project from [Day 17](../day-17-dvc-experiments/), clean and on `main`, or the [catch-up block](../README.md#starting-in-the-middle).

### 1. Tag the current state

```bash
cd ~/fraud-detection
source ml-env/bin/activate
git status --short
git tag v1.0
```

`git status --short` must print nothing. A tag names a **commit**, so changes that you have not committed are not part of it.

### 2. Receive the new data

```bash
python make_transactions.py data/raw/transactions_v2.csv --rows 4000 --seed 2
git status --short
```

```text
?? data/raw/transactions_v2.csv
```

`??` means "untracked and not ignored". Remember this line.

### 3. Make a branch and swap the data

```bash
git checkout -b v2-improved
cp data/raw/transactions_v2.csv data/raw/transactions.csv
git status --short
dvc status data/raw/transactions.csv.dvc
```

`-b` creates the branch and switches to it. We copy the new data **over** the old file, so that no path in `dvc.yaml` has to change.

`git status` shows nothing new, although the most important file of the project changed. Git ignores that file. DVC does notice:

```text
data/raw/transactions.csv.dvc:
	changed outs:
		modified:           data/raw/transactions.csv
```

### 4. Record the new hash

```bash
dvc add data/raw/transactions.csv
git diff data/raw/transactions.csv.dvc
```

```diff
-- md5: 3e3d0c438d6de33d8b008f37b6919369
-  size: 37068
+- md5: ff855715146c8e12742d86e642594b57
+  size: 75243
```

This is link 2 of the chain. If you see no difference here, stop: the content did not change.

### 5. Run the pipeline

```bash
dvc repro
```

All three stages run, because the raw data is at the beginning of the chain:

```text
Processed 4000 rows, kept 3930
Split into 3144 training and 786 test rows
Trained 100 trees: {'accuracy': 0.869, 'f1_score': 0.7542}
```

### 6. Commit exactly what you mean

```bash
git add data/raw/transactions.csv.dvc dvc.lock metrics.json
git commit -m "Track v2 dataset"
dvc push
```

**Do not use `git add .` here.** I tested it. `transactions_v2.csv` is in no `.gitignore`, so `git add .` puts the complete file into Git:

```text
A  data/raw/transactions_v2.csv
```

That is precisely the accident that [Day 11](../day-11-track-dataset/) repaired.

### 7. Prove that the versions differ

```bash
git diff v1.0 v2-improved -- data/raw/transactions.csv.dvc
dvc diff v1.0 v2-improved
```

The first command must **not** be empty. This one check would have saved me my failed attempt. `dvc diff` gives you the same information for all data files:

```text
Modified:
    data/processed/clean_transactions.csv
    data/processed/test.csv
    data/processed/train.csv
    data/raw/transactions.csv
    models/model.pkl
```

### 8. Go back, half of the way

```bash
git checkout main
wc -l data/raw/transactions.csv
dvc status data/raw/transactions.csv.dvc
```

`wc -l` counts lines. The answer is **4001**: 4,000 rows and a header. You are on `main`, and the data is still version 2. DVC reports it as `modified`.

### 9. Go back completely

```bash
dvc checkout
wc -l data/raw/transactions.csv
md5sum data/raw/transactions.csv
dvc status
```

```text
2001 data/raw/transactions.csv
3e3d0c438d6de33d8b008f37b6919369  data/raw/transactions.csv
Data and pipelines are up to date.
```

The hash is the one in the pointer of `v1.0`. The clean data, the two splits and the model also went back. The repository's [tests](../../tests/test_dvc.py) check the same: the old data returns only after `dvc checkout`.

### 10. Let Git remember the second step

```bash
dvc install
git checkout v2-improved
wc -l data/raw/transactions.csv
git checkout main
```

`dvc install` adds three Git **hooks**, small programs that Git starts at certain moments. One of them runs `dvc checkout` after each `git checkout`. This time the count is 4001 immediately. Another hook runs `dvc push` before each `git push`. Hooks are not part of the repository, so each person has to run `dvc install` once in their own clone.

## What went wrong for me

The check told me that both versions had the same dataset hash. So one link of the chain was missing: I had not copied the file, or not recorded the new hash, or not committed the pointer. My notes do not show which one.

While writing this lesson, I tried leaving out `dvc add` and running only `dvc repro`. With DVC 3.68, that also updated the pointer file. So forgetting `dvc add` alone does not explain it, if I ran the pipeline and committed the pointer.

I repaired it by repeating the whole chain on the branch and adding the three files **by name**. The real mistake was that I had not looked. `git diff v1.0 v2-improved` takes two seconds, and I trusted my commands instead.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| `git checkout` without `dvc checkout` | Old pointer, new data | Run both, or use `dvc install` |
| Tagging before you commit | The tag points to an older state | Check `git status` first |
| `git add .` with loose data files around | Data goes into Git | Add files by name |
| Editing the data and then running `dvc checkout` | DVC refuses, to protect your unsaved work | Record it with `dvc add`. Use `--force` only if you want to lose it |

## In real projects

- Do not conclude from the two scores (0.7558 and 0.7542) that version 2 is worse. Each score was measured on **different rows**, because the split was made from different data. To compare two models, test both on the same rows.
- A tag can still be moved or deleted. Protect release tags on the server, so that `v1.0` means the same next year.
- Run `dvc push` for every version you may need again. The command `dvc gc` cleans the cache, and it can delete versions that you did not tell it to keep. With `--cloud` it deletes from the remote too.
- Many teams do not keep one branch per dataset for a long time. They merge the better version into `main` and mark releases with tags.

## Check your understanding

<details>
<summary>1. After <code>git checkout v1.0</code>, your data has 4,000 rows. Is DVC broken?</summary>

No. Git restored the pointer, and nobody asked DVC to restore the data. Run `dvc checkout`.
</details>

<details>
<summary>2. Do two versions of a 10 GB file need 20 GB in the cache?</summary>

Yes, about that. DVC stores whole files. A small change in a single large file costs a full copy. If you split the data into many files, only the changed ones are stored again.
</details>

<details>
<summary>3. A colleague clones the repository, checks out <code>v2-improved</code> and runs <code>dvc checkout</code>. It fails. Why?</summary>

Their cache is empty. They need `dvc pull`, and it works only if you ran `dvc push` for this version.
</details>

## Exercises

1. Repeat the mistake: make a branch, copy new data, and commit without the pointer. Which command shows you the problem fastest?
2. Use `dvc metrics show --all-branches` to see the scores of both branches in one table.
3. Without leaving `main`, read the v2 pointer with `git show v2-improved:data/raw/transactions.csv.dvc`. Then find that file in the cache by its hash.

## Summary

A tag marks a fixed commit, and a branch moves with your work. Git versions the pointer, DVC versions the data, so going to another version needs `git checkout` **and** `dvc checkout`. New data belongs to a branch only when its new hash is committed there, and `git diff` proves it.

**Next:** [Day 19](../day-19-dvc-capstone/) puts all of this into one release.
