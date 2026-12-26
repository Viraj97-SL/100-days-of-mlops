# Day 10: Initialize DVC in an Existing Git Repository

**Time:** 35 minutes · **Tools:** DVC, Git

## What you will learn

- What Git really stores, and why large files hurt it
- What a hash is, and how it can stand in for a file
- How DVC and Git divide the work
- How to add DVC to an existing project, and what each new file is for

## The problem

Your team keeps the code of its fraud-detection model in Git. The data travels in other ways: by email, on a USB stick, in a shared folder with names like `transactions_new_FINAL.csv`.

Then a customer asks why the model rejected their payment in March. To answer, you need the March model, the March code **and** the March data. Git gives you the code in a second. The data is gone, because someone saved a new file over the old one.

"Then put the data in Git too", says a colleague. They try it. The repository grows by gigabytes, a clone takes twenty minutes, and GitHub refuses the largest file.

The team decides to use DVC. Your job today is to add it to the existing repository and record that in Git. You are done when a new commit contains DVC's own files, and `dvc status` runs without an error.

## Theory

### What Git stores

Many people believe that Git stores the *changes* between versions. It does not. Each commit is a **snapshot**: a record of what every file looked like at that moment. If a file did not change, Git reuses the copy it already has. If one byte changed, Git stores the whole new file again, compressed.

For code this is fine. A Python file has a few kilobytes and compresses well. Git also has a second trick: from time to time it packs similar versions together and keeps only the difference.

Data and models break both assumptions:

| | Code | Data and models |
|---|---|---|
| Size | Kilobytes | Megabytes to terabytes |
| Compresses well | Yes | Often not: images, Parquet files and models are already dense |
| New version looks like the old one | Mostly | A retrained model can differ almost everywhere |
| Useful to read line by line | Yes | Rarely |

There is one more problem. A Git clone normally contains **the whole history**. A large file that you added and deleted a year ago is still downloaded by every new colleague.

### Hashes: a fingerprint for a file

To solve this, we need a small thing that can represent a large file. That is what a **hash** does. A hash function reads a file of any size and produces a short text of fixed length:

```bash
printf 'hello\n' | md5sum
printf 'hello!\n' | md5sum
```

```text
b1946ac92492d2347c6235b4d2611184  -
8b8db3dfa426f6bdb1798d578f5239ae  -
```

Two properties matter here:

- The **same** content always gives the **same** hash, on every computer.
- The **smallest** change gives a completely **different** hash.

So if two files have the same hash, you can treat them as the same file. `md5` is the name of the hash function that DVC uses. It is good at noticing accidental changes. It is not a protection against an attacker, because people know how to build two different files with the same MD5.

### Content addressing

Normally you find a file by its *name* and *place*: `data/raw/transactions.csv`. The name tells you nothing about what is inside.

**Content addressing** turns this around. You store a file under its hash, so the address **is** the fingerprint of the content. Think of a cloakroom. The attendant does not care whether you call it "my good coat". They hang it on hook 47 and give you ticket 47. The ticket is tiny, it fits in your wallet, and it leads to exactly one coat.

### How DVC and Git share the work

DVC uses that idea:

- The large file goes to the cloakroom: a folder called the **cache**.
- The ticket is a small text file, called a **pointer file**, which contains the hash.
- Git stores the ticket.

```mermaid
flowchart LR
  F["transactions.csv (large)"] -->|"stored under its hash"| C["DVC cache"]
  F -->|"hash written to"| P["transactions.csv.dvc (small text)"]
  P -->|"committed"| G["Git"]
```

Every commit now contains the exact ticket for the exact data. If you go back to the March commit, you get the March ticket, and DVC can fetch the March data. DVC does not replace Git. It adds the part that Git is bad at.

You will create the first pointer file tomorrow. Today you prepare the project.

## Step by step

### 1. See the problem with your own eyes

Make a throwaway repository, and commit a 20 MB file of random bytes. It stands in for a trained model.

```bash
mkdir ~/git-size-demo && cd ~/git-size-demo
git init
head -c 20000000 /dev/urandom > model.bin
git add . && git commit -m "Model v1"
du -sh .git
```

`head -c 20000000` takes the first 20 million bytes, `/dev/urandom` is a source of random bytes, and `du -sh .git` shows the size of Git's own folder.

Now "retrain" the model, and after that delete it:

```bash
head -c 20000000 /dev/urandom > model.bin
git commit -am "Model v2"
du -sh .git
git rm model.bin && git commit -m "Delete the model"
du -sh .git
```

I got these three sizes:

```text
20M	.git
39M	.git
39M	.git
```

The second version cost as much as the first. Deleting the file saved nothing. Remove the demo with `rm -rf ~/git-size-demo`.

### 2. Create the practice project

You will use this project until Day 18.

```bash
cp -r ~/100-days-of-mlops/02-dvc/day-10-dvc-init/start ~/fraud-detection
cd ~/fraud-detection
python3 -m venv ml-env
source ml-env/bin/activate
pip install -r requirements.txt
```

The folder holds a list of libraries and a script that makes up payment data. If virtual environments are new to you, read [Day 1](../../01-foundations/day-01-virtual-environments/) first.

Now make it a Git repository with one commit, because the task is about adding DVC to a project that **already** uses Git:

```bash
git init -b main
printf 'ml-env/\n__pycache__/\n' > .gitignore
git add .
git commit -m "Initial commit"
```

`-b main` names the first branch `main`. The `.gitignore` file lists what Git should not look at.

### 3. Initialise DVC

```bash
dvc init
```

```text
Initialized DVC repository.

You can now commit the changes to git.
```

DVC looks for a Git repository and connects to it. Outside one, it stops:

```text
ERROR: failed to initiate DVC - ... is not tracked by any supported SCM tool (e.g. Git).
```

(SCM means "source code management", which is Git in our case.)

### 4. Look at what changed

```bash
git status --short
```

```text
A  .dvc/.gitignore
A  .dvc/config
A  .dvcignore
```

`A` in the first column means "already added". `dvc init` stages its own files, so you do not need `git add`.

| File or folder | Purpose | In Git? |
|---|---|---|
| `.dvc/config` | Settings for the whole team, such as where the data is stored. Empty for now | Yes |
| `.dvc/config.local` | Your private settings, such as passwords. Appears when you need it | No |
| `.dvc/cache/` | The cloakroom: the actual data files. Appears with the first file | No |
| `.dvc/tmp/` | DVC's working files | No |
| `.dvc/.gitignore` | Keeps the three items above out of Git | Yes |
| `.dvcignore` | Files that DVC should skip, in the same format as `.gitignore` | Yes |

Read the rule file yourself with `cat .dvc/.gitignore`. It is three lines long, and it is what keeps your passwords and your data out of Git.

### 5. Commit

```bash
git commit -m "Initialize DVC"
```

### 6. Check

```bash
git show --stat HEAD
dvc status
```

The first command lists the files in the newest commit. There should be three. The second prints:

```text
There are no data or pipelines tracked in this project yet.
```

That is correct. The cloakroom is open, and nobody has handed in a coat.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Running `dvc init` before `git init` | The error shown in step 3 | Create the Git repository first |
| Running it in a subfolder of the repository | DVC refuses, unless you add `--subdir` | Go to the top folder of the project |
| Not committing afterwards | Colleagues who clone the project do not have DVC set up | Commit the three files |
| Deleting `.dvc/cache` to save space | You may lose the only copy of older data | First push the data to a remote (Day 12) |

## In real projects

- **`dvc init` does not back anything up.** Until you add a remote and run `dvc push` ([Day 12](../day-12-dvc-remote-push/)), the data exists only on your machine.
- GitHub rejects files over 100 MB. By the time you see that error, the file is already in your local history, so agree on DVC before the first dataset arrives.
- Small files that people read, such as a list of country codes, are fine in Git. Use DVC for files that are large, binary or changed by a program.

## Check your understanding

<details>
<summary>1. You add one row to a 500 MB CSV file and commit it to Git. What does Git store?</summary>

A complete new compressed copy of the file. Git may later pack the two similar versions together to save space, but the commit itself is a snapshot.
</details>

<details>
<summary>2. Two colleagues have a file with the same MD5 hash but with different names. What does DVC conclude?</summary>

That the content is the same. The name is not part of the hash.
</details>

<details>
<summary>3. A pointer file is in Git, and the project is on GitHub. Is the data on GitHub too?</summary>

No. Only the small text file with the hash is there. The data is in a DVC cache or in a DVC remote.
</details>

## Exercises

1. Make a copy of any photo, change its name, and run `md5sum` on both files. Then open one in an image editor, save it with a small change, and compare again.
2. Repeat step 1 with a text file of 20 MB in which only one line changes. Compare `du -sh .git` before and after `git gc`, the command that packs similar versions. Why does it help here and not with the random file?
3. Run `dvc init` in a folder without Git, and read the whole error message. Which two options does it offer?

## Summary

Git stores snapshots, and it keeps them forever, so large files make a repository slow for everyone. DVC keeps the large file in a cache under its hash, and Git keeps only a small pointer with that hash. One commit then describes the code and the exact data. `dvc init` prepares a project for this, but it does not store or back up anything yet.

**Next:** [Day 11](../day-11-track-dataset/) hands the first dataset to DVC, after someone gave it to Git by mistake.
