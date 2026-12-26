# Day 14: Create a DVC Pipeline for Data Processing

**Time:** 50 minutes · **Tools:** DVC

## What you will learn

- What a pipeline is, and why its order should not live in your head
- How `dvc.yaml` describes stages, dependencies and outputs
- How DVC decides what to run and what to skip
- What `dvc.lock` is for
- How one missing letter can cut a pipeline in two

## The problem

Raw data is messy. Before anyone can train a model, two scripts must run:

1. `process_data.py` removes bad rows from `transactions.csv`.
2. `split_data.py` divides the clean rows into a part for training and a part for testing.

Until now, people ran them by hand. Last week a colleague received new raw data and ran only the second script. It split the **old** clean file, without any error. The team trained on outdated data for a week.

Someone began to describe the steps for DVC in a file called `dvc.yaml`, so that one command, `dvc repro`, runs everything in the right order. The first stage works. The second one stops with "No such file".

You are done when `dvc repro` runs both stages, and `dvc status` says that everything is up to date. The Python scripts are correct and must not be changed.

## Theory

### Stages, dependencies and outputs

A **pipeline** is a chain of steps in which one step uses the results of another. DVC calls a step a **stage**. You describe each stage with three facts:

| Key | Question | Example |
|---|---|---|
| `cmd` | What should run? | `python src/data/process_data.py` |
| `deps` (dependencies) | What does it need? | The raw data **and the script itself** |
| `outs` (outputs) | What does it produce? | The clean data |

The script is a dependency because a change in the code can change the result, exactly like a change in the data.

### DVC finds the order itself

Notice what is missing: you never write "run this first". DVC compares the lists. If the output of stage A is a dependency of stage B, then A must run before B.

The result is a drawing with boxes and arrows, called a **DAG** (directed acyclic graph):

- **Graph:** things connected by lines.
- **Directed:** the lines are arrows. They have a direction.
- **Acyclic:** no circles. A cannot wait for B while B waits for A.

```mermaid
flowchart LR
  R["transactions.csv"] --> P["process_data"] --> C["clean_transactions.csv"] --> S["split_data"]
  S --> T["train.csv"] & E["test.csv"]
```

You will meet DAGs again in Prefect, Airflow and Argo. The idea is the same everywhere.

The arrows depend on **names**. If the output is `clean_transactions.csv` and the dependency says `clean_transaction.csv`, then for DVC these are two unrelated files, and there is no arrow.

### Skipping work that is already done

On [Day 5](../../01-foundations/day-05-makefile/) you met `make`, which also skips finished steps. `make` compares the *time* of the files. DVC compares their *content*, with hashes. If you only open and save a file, its time changes and its hash does not, so DVC runs nothing.

For each stage, `dvc repro` asks: "Are the command, all dependencies and all outputs exactly as they were last time?" If yes, skip. If no, run.

### `dvc.lock`: the memory

To answer "as last time", DVC must remember. It writes the hashes of the last successful run to **`dvc.lock`**:

| File | Written by | Contains |
|---|---|---|
| `dvc.yaml` | You | The plan: what should happen |
| `dvc.lock` | DVC | The record: what happened, with exact hashes |

It is the same pair of ideas as the wish list and the lockfile on [Day 3](../../01-foundations/day-03-uv-lockfile/). The lock file also does the job of the `.dvc` pointers from Day 11, for everything the pipeline produces. You do not run `dvc add` on an output. It is already tracked.

## Step by step

You need the project from [Day 13](../day-13-dvc-pull/), or the [catch-up block](../README.md#starting-in-the-middle).

### 1. Copy the scripts and the broken pipeline

```bash
cd ~/fraud-detection
source ml-env/bin/activate
cp -r ~/100-days-of-mlops/02-dvc/day-14-dvc-pipeline/start/. .
cat dvc.yaml
```

```yaml
stages:
  process_data:
    cmd: python src/data/process_data.py
    deps:
      - data/raw/transactions.csv
      - src/data/process_data.py
    outs:
      - data/processed/clean_transactions.csv

  split_data:
    cmd: python src/data/split_data.py
    deps:
      - data/processed/clean_transaction.csv
      - src/data/split_data.py
    outs:
      - data/processed/train.csv
      - data/processed/test.csv
```

Read both scripts too. They are short.

### 2. Run it

```bash
dvc repro
```

`repro` is short for "reproduce".

```text
'data/raw/transactions.csv.dvc' didn't change, skipping
Running stage 'process_data':
> python src/data/process_data.py
Processed 2000 rows, kept 1963
Generating lock file 'dvc.lock'
Updating lock file 'dvc.lock'

ERROR: failed to reproduce 'split_data': [Errno 2] No such file or directory: '.../data/processed/clean_transaction.csv'
```

The first stage worked. The second needs a file that does not exist.

### 3. Draw the pipeline

You could compare the names letter by letter. A picture is faster:

```bash
dvc dag
```

```text
+-------------------------------+
| data/raw/transactions.csv.dvc |
+-------------------------------+
                *
                *
                *
        +--------------+
        | process_data |
        +--------------+
+------------+
| split_data |
+------------+
```

`split_data` stands alone. Nothing leads to it. Now you know what to look for: a dependency of `split_data` that matches no output. It is the missing `s` in `clean_transaction.csv`.

### 4. Correct the name

```diff
   split_data:
     deps:
-      - data/processed/clean_transaction.csv
+      - data/processed/clean_transactions.csv
```

Run `dvc dag` again. The three boxes are now connected. The complete file is [`solution/dvc.yaml`](solution/dvc.yaml).

### 5. Run it again

```bash
dvc repro
dvc status
```

```text
'data/raw/transactions.csv.dvc' didn't change, skipping
Stage 'process_data' didn't change, skipping
Running stage 'split_data':
> python src/data/split_data.py
Split into 1570 training and 393 test rows
Updating lock file 'dvc.lock'
...
Data and pipelines are up to date.
```

DVC did not repeat the first stage. It had already succeeded, and nothing in it changed.

### 6. A trap that the failed run left behind

Before you commit, look closely:

```bash
cat data/processed/.gitignore
```

```text
/train.csv
/test.csv
```

One name is missing: `clean_transactions.csv`. DVC normally adds each output to `.gitignore`, so that Git cannot take the data. In my tests with DVC 3.68, the run that ended with an error did not write this line, and the next run skipped the stage, so the line never came. A `git add .` would now put the clean data into Git, which is the accident from Day 11.

Run that one stage again. `-f` means "force", so run it even though nothing changed:

```bash
dvc repro -f process_data
cat data/processed/.gitignore
```

All three names are there now. If the first run in your project succeeds, you never see this problem.

### 7. Read the lock file and commit

```bash
cat dvc.lock
```

Find `clean_transactions.csv`. It appears twice, as an output of the first stage and as a dependency of the second, with the same hash. That is the arrow of the graph, in numbers.

```bash
git add dvc.yaml dvc.lock src data/processed/.gitignore
git commit -m "Add the data pipeline"
git status --short
dvc push
```

`git status --short` should print nothing, and `dvc push` uploads the three new files.

### 8. Watch DVC decide

```bash
dvc repro
touch src/data/split_data.py
dvc status
echo "# a comment" >> src/data/split_data.py
dvc status
```

The first command skips everything. `touch` changes only the time of the file, and DVC still says "up to date". The comment changes the content, so `split_data` is now out of date:

```text
split_data:
	changed deps:
		modified:           src/data/split_data.py
```

Undo it with `git restore src/data/split_data.py`.

## What went wrong for me

In the lab, my file had exactly this missing `s`. The message named the wrong file in full, `clean_transaction.csv`, and I still did not see the difference. I pasted the file and the error and asked for help.

What I learned: do not compare such names by eye. Copy the name out of the error message and search for it in `dvc.yaml`. If it appears only once, no stage produces it.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| A typo in a dependency | The stage loses its connection, as above | `dvc dag` before a long run |
| Leaving the script out of `deps` | You change the code, and DVC skips the stage | List every script the stage uses |
| Two stages with the same output | DVC refuses the file | One output has one producer |
| Running `dvc add` on a pipeline output | DVC refuses, because the file already belongs to a stage | Let `dvc.lock` track it |
| Not committing `dvc.lock` | Nobody can fetch your results | Commit it together with `dvc.yaml` |

## In real projects

- List **everything** that can affect a result, including shared modules and configuration files. DVC cannot notice a change in a file it does not know about. It will say "up to date", and it will be wrong.
- Commit `dvc.lock` in the same commit as the code that produced it. That commit is then a complete recipe with a complete result.
- Keep stages separate if they change at different times. If cleaning takes an hour and training takes a minute, you do not want to clean again for every new model setting.

## Check your understanding

<details>
<summary>1. Where in <code>dvc.yaml</code> does it say that <code>process_data</code> runs first?</summary>

Nowhere directly. DVC concludes it, because the output of `process_data` is a dependency of `split_data`.
</details>

<details>
<summary>2. You replace the raw data with a new file and run <code>dvc repro</code>. What runs?</summary>

Both stages. The hash of the raw data changed, so `process_data` runs. If that changes the clean data, then `split_data` runs as well. If the clean data came out identical, `split_data` would be skipped.
</details>

<details>
<summary>3. What do you lose if <code>dvc.lock</code> is not in Git?</summary>

The record of which exact data versions belong to the commit. A colleague cannot pull the results and has to run everything again.
</details>

## Exercises

1. Remove `src/data/split_data.py` from the `deps` of its stage, and run `dvc repro`. Then change the script, and run it again. What does DVC do? Explain why this is dangerous, and restore `dvc.yaml`.
2. Add a third stage, `count_rows`, that depends on `train.csv` and writes the number of rows to a file. Check your work with `dvc dag`.
3. Break the first script on purpose, for example with a wrong column name. What happens to the second stage?

## Summary

A pipeline describes each step by what it runs, needs and produces. DVC builds the order from the file names, skips steps whose inputs have the same hashes, and records the result in `dvc.lock`. A wrong name does more than lose a file: it removes the link between two stages, and `dvc dag` makes that visible in seconds.

**Next:** [Day 15](../day-15-dvc-params/) adds a training stage with a setting you can change.
