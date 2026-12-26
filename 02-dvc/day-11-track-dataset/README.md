# Day 11: Track a Dataset with DVC

**Time:** 35 minutes · **Tools:** DVC, Git

## What you will learn

- What "tracked by Git" means, and why `.gitignore` cannot undo it
- What happens inside `dvc add`
- How to read a pointer file
- Why removing a file from Git does not remove it from Git's history

## The problem

Yesterday the team agreed on a rule: every dataset is tracked by DVC, not by Git. Today a teammate, who missed that meeting, committed `data/raw/transactions.csv` directly to Git.

You try the obvious repair, `dvc add`, and DVC refuses. Git already owns the file, and the two tools must not both manage it.

You are done when three things are true:

1. Git no longer tracks the CSV file.
2. The file is still on your disk. Nobody may lose data.
3. Git tracks a small DVC pointer file in its place.

## Theory

### What "tracked" means

Git divides the files in your folder into three groups:

| Group | Meaning |
|---|---|
| **Tracked** | On Git's list. Git watches it for changes |
| **Untracked** | Git sees the file but does nothing with it |
| **Ignored** | Untracked, and matched by a rule in `.gitignore`, so Git does not mention it |

The list is called the **index** or **staging area**. `git add` puts a file on it.

Here is the point that surprises people: `.gitignore` works only on files that are **not** on the list yet. If a file is already tracked, adding it to `.gitignore` changes nothing. You must take it off the list first.

### Two ways to take a file off the list

| Command | Off Git's list? | Deleted from your disk? |
|---|---|---|
| `git rm file` | Yes | **Yes** |
| `git rm --cached file` | Yes | No |

`--cached` means "only change the index". That one word is the difference between a repair and a second accident.

### What `dvc add` does

`dvc add data/raw/transactions.csv` performs four small jobs:

1. It reads the file and calculates its MD5 hash.
2. It stores the content in `.dvc/cache/`, under a name made from the hash.
3. It writes the pointer file `transactions.csv.dvc`.
4. It adds the original name to `data/raw/.gitignore`, so Git cannot pick it up again.

```mermaid
flowchart LR
  A["dvc add transactions.csv"] --> C["content goes to .dvc/cache"]
  A --> P["transactions.csv.dvc is written"]
  A --> I["name goes into .gitignore"]
  P --> G["you commit these two"]
  I --> G
```

### Is the file now on the disk twice?

You still have `data/raw/transactions.csv`, and there is a copy in the cache. Some articles say that DVC replaces your file with a symbolic link to the cache. By default, that is not true. DVC first tries a **reflink** and otherwise makes a normal **copy**.

A reflink is a feature of some file systems (APFS on a Mac, Btrfs and XFS on Linux). Two files share the same space on the disk until you change one of them. It is safe, fast and free. If your file system cannot do it, DVC copies, and the file uses its space twice. For very large data you can switch DVC to links with the `cache.type` setting. Then you must not edit a file in place, because you could change the cached version too.

### History does not forget

A Git commit is never edited. When you stop tracking a file, you make a **new** commit in which the file is missing. The old commit still exists, and it still contains the data. You will prove this in step 7.

## Step by step

You need the project from [Day 10](../day-10-dvc-init/). If you skipped it, the [module page](../README.md#starting-in-the-middle) shows how to catch up.

### 1. Make the teammate's mistake

```bash
cd ~/fraud-detection
source ml-env/bin/activate
python make_transactions.py data/raw/transactions.csv
git add data
git commit -m "Add transactions dataset"
head -4 data/raw/transactions.csv
```

```text
transaction_id,amount,hour,num_tx_past_day,is_fraud
1,2047.77,6,6,0
2,3801.9,6,1,1
3,577.49,6,7,0
```

Each row is one card payment: the amount, the hour of the day, how many payments the card made in the past day, and the answer that a model should learn (`1` means fraud).

### 2. Try the obvious repair

```bash
dvc add data/raw/transactions.csv
```

```text
ERROR:  output 'data/raw/transactions.csv' is already tracked by SCM (e.g. Git).
    You can remove it from Git, then add to DVC.
        To stop tracking from Git:
            git rm -r --cached 'data/raw/transactions.csv'
            git commit -m "stop tracking data/raw/transactions.csv"
```

This is a good error message. It names the cause and the solution.

### 3. Take the file off Git's list

```bash
git rm --cached data/raw/transactions.csv
ls data/raw
```

Git prints `rm 'data/raw/transactions.csv'`, which looks alarming. The `ls` proves that the file is still there.

### 4. Hand it to DVC

```bash
dvc add data/raw/transactions.csv
```

DVC now accepts it, and tells you which files to give to Git:

```text
To track the changes with git, run:

	git add data/raw/.gitignore data/raw/transactions.csv.dvc
```

### 5. Read what it wrote

```bash
cat data/raw/transactions.csv.dvc
```

```yaml
outs:
- md5: 3e3d0c438d6de33d8b008f37b6919369
  size: 37068
  hash: md5
  path: transactions.csv
```

This is the whole pointer file. It says: "the file `transactions.csv` has 37,068 bytes, and its content has this MD5 hash". Compare it with the cache:

```bash
md5sum data/raw/transactions.csv
find .dvc/cache -type f
```

```text
3e3d0c438d6de33d8b008f37b6919369  data/raw/transactions.csv
.dvc/cache/files/md5/3e/3d0c438d6de33d8b008f37b6919369
```

The address in the cache is the hash, cut after the first two characters. The short folder name `3e` prevents one folder from holding millions of files.

### 6. Commit the pointer

```bash
git add data/raw/transactions.csv.dvc data/raw/.gitignore
git commit -m "Track transactions dataset with DVC"
```

Check from both sides:

```bash
git ls-files data
ls data/raw
```

`git ls-files` prints Git's list. It shows the pointer and `.gitignore`, and not the CSV file. `ls` shows that the CSV file is on the disk.

### 7. Look into the past

`HEAD~1` means "one commit before the newest one", and `git show COMMIT:FILE` prints a file as it was then:

```bash
git show HEAD~1:data/raw/transactions.csv | head -3
```

```text
transaction_id,amount,hour,num_tx_past_day,is_fraud
1,2047.77,6,6,0
2,3801.9,6,1,1
```

The data is still in Git. You fixed the **future** of the repository, and its past is unchanged. For a small, harmless file you can live with that. For customer data you cannot. See "In real projects" below.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| `git rm` without `--cached` | The file disappears from your disk | `git restore --staged --worktree data/raw/transactions.csv` brings it back, if you have not committed yet |
| Adding the file to `.gitignore` and stopping there | Git still tracks it | Use `git rm --cached` |
| Forgetting to commit the `.dvc` file | Colleagues do not know that the data exists | Commit the pointer and `.gitignore` together |
| Editing the data later without `dvc add` | The pointer still describes the old version | Run `dvc add` again and commit the new pointer |

## In real projects

- If the file contained personal data or secrets, rewrite the history with a tool such as `git filter-repo`, ask everybody to clone again, and replace any password that was in it. Copies on other computers are outside your control, so treat the secret as known.
- Prevent the next accident. The `check-added-large-files` hook from [Day 8](../../01-foundations/day-08-pre-commit/) refuses a commit with a large file.
- You can give DVC a whole folder: `dvc add data/raw/images`. It writes one pointer for the folder, which is much better than thousands of pointers for thousands of images.

## Check your understanding

<details>
<summary>1. You add <code>data/</code> to <code>.gitignore</code>, but <code>git status</code> still reports changes in <code>data/raw/transactions.csv</code>. Why?</summary>

The file is already tracked. Ignore rules apply only to files that Git does not track yet. Run `git rm --cached` first.
</details>

<details>
<summary>2. After this lesson, does the repository get smaller?</summary>

No. The old commit still contains the CSV file, and every full clone downloads it. Only rewriting the history removes it.
</details>

<details>
<summary>3. The pointer file has five short lines. How can it represent a file of many gigabytes?</summary>

It contains the hash of the content. The hash identifies exactly one version of the file, and it is also the address of that version in the cache.
</details>

## Exercises

1. Copy the CSV to `data/raw/copy.csv` and run `dvc add` on it. How many files are in the cache now? Explain the result, then undo it: delete the copy and its `.dvc` file, and run `git restore data/raw/.gitignore`.
2. Add one line to `transactions.csv` and run `dvc status`. Then run `dvc checkout --force` and look at the file again. What did DVC do, and where did the old content come from?
3. Run `ls -li` on the CSV file and on its copy in the cache. The first number is the inode, the identity of a file on the disk. Are they the same file or two files?

## Summary

Git ignores only what it does not already track, so you take the file off its list with `git rm --cached` first. `dvc add` then stores the content under its hash, writes a pointer file, and updates `.gitignore`. You commit the pointer. The earlier commit still contains the data, and only a rewrite of the history can change that.

**Next:** [Day 12](../day-12-dvc-remote-push/) moves the data off your laptop to a place the team can reach.
