# Day 19: Complete a Production DVC Pipeline with SeaweedFS Remote

**Time:** 60 minutes · **Tools:** DVC, Git, SeaweedFS (optional)

## What you will learn

- How to complete a pipeline of five stages that somebody else began
- How to tell "the script failed" from "the script and the pipeline disagree"
- What belongs in a release, and how to test one like a stranger
- Why a validation stage may protect nothing, and how to turn it into a real gate

## The problem

You take over a second project, `ml-pipeline`. It should become the team's first proper **release**: a version that anyone can fetch and reproduce in a year.

The previous owner left it half finished:

- Three stages exist: `ingest` (is the raw file there?), `validate` (is the data sensible?) and `preprocess` (clean it).
- One of them declares the **wrong output file**, so `dvc repro` stops.
- Two stages are missing: `train` (build the model) and `evaluate` (test it on data it has never seen). Their scripts are finished.

You are done when:

1. `dvc repro` runs all five stages.
2. The data and the model are in the remote.
3. Everything else is committed, and the commit has the tag `v1.0`.
4. A **fresh clone** of `v1.0` can pull the data, and DVC says that everything is up to date.

## Theory

### The complete picture

```mermaid
flowchart LR
  D["data.csv"] --> I["ingest"]
  D --> V["validate"]
  D --> P["preprocess"] --> T["train"] --> E["evaluate"]
```

Each part comes from an earlier day:

| Part | Day | Stored in |
|---|---|---|
| Raw data and its pointer | 11 | Remote, with the pointer in Git |
| `dvc.yaml`, the plan | 14 | Git |
| `dvc.lock`, the record | 14 | Git |
| `params.yaml`, the settings | 15 | Git |
| `metrics.json` and the reports | 16 | Git, with `cache: false` |
| Clean data and model | 14, 15 | Remote |
| The name `v1.0` | 18 | Git tag |

### "Does not exist" has two meanings

After a stage ends, DVC checks that every declared output is there. If one is missing, you see `output '...' does not exist`. There are two possible causes:

- The script failed, or did not get to the point where it writes the file.
- The script worked, and wrote a file with **another name**.

Look at the lines above the error. If the script printed its success message, you have the second case.

### Training score and test score

The script `train.py` divides the clean data. It uses 80% for training and saves the other 20% as `test_split.csv`. For its own score it uses **cross-validation**: it divides the training part into five pieces, trains five times, and each time scores the model on the piece that was left out. The average is steadier than a single score.

`evaluate.py` then tests the finished model **once** on `test_split.csv`, which no training step has seen. This is the honest number for the outside world.

### What a gate is

Look at the picture again. An arrow leads from `data.csv` to `validate`, and **no arrow leads from `validate` to anything**.

A **validation gate** is a check that stops bad data from going further. For that, two things are needed:

1. The next stage must **depend** on the result of the check. Otherwise DVC sees no reason to wait for it.
2. The check must **fail** when the data is bad. In a terminal, a program reports failure with an **exit code** other than 0. If it only writes "invalid" into a report, DVC considers the stage a success.

Our pipeline has neither. It has a smoke detector that writes "fire" into a notebook. You will see this happen, and then repair it.

## Step by step

### 1. Set up the project

We use the environment and the storage folder from the earlier days.

```bash
cd ~/fraud-detection && source ml-env/bin/activate
cp -r ~/100-days-of-mlops/02-dvc/day-19-dvc-capstone/start ~/ml-pipeline
cp make_transactions.py ~/ml-pipeline/
cd ~/ml-pipeline

git init -b main
printf 'ml-env/\n__pycache__/\n' > .gitignore
dvc init
dvc remote add -d storage ../dvc-storage
python make_transactions.py data/raw/data.csv
dvc add data/raw/data.csv
git add .
git commit -m "Start the capstone project"
```

`git add .` is safe here, because `dvc add` has already put the data on the ignore list. In the lab, the remote was a SeaweedFS bucket, configured as on [Day 12](../day-12-dvc-remote-push/).

### 2. Run it and read all of the output

```bash
dvc repro
```

```text
Running stage 'validate':
> python scripts/validate.py
Validation: 2000 rows, valid=True

Running stage 'preprocess':
> python scripts/preprocess.py
Preprocessed: 1963 clean rows
ERROR: failed to reproduce 'preprocess': output 'data/processed/features.csv' does not exist
```

The line above the error says `Preprocessed: 1963 clean rows`. The script **worked**. So the name is wrong.

### 3. Find the real name

Do not guess. Ask the disk, or ask the code:

```bash
ls data/processed/
grep -n "to_csv" scripts/preprocess.py
```

```text
clean.csv
11:clean.to_csv("data/processed/clean.csv", index=False)
```

`grep -n` searches for a text and prints the line number. `to_csv` is the pandas function that writes a table, so this finds every table the script writes.

In `dvc.yaml`, change the output of `preprocess` to `data/processed/clean.csv`. The script is right and the description of it is wrong, so we correct the description.

### 4. Add the two missing stages

Before you write them, open `scripts/train.py` and `scripts/evaluate.py`, and list what each one reads and writes. Then add this to the end of `dvc.yaml`:

```yaml
  train:
    cmd: python scripts/train.py
    deps:
      - data/processed/clean.csv
      - scripts/train.py
    params:
      - n_estimators
      - max_depth
      - test_size
      - random_seed
    outs:
      - models/model.pkl
      - data/processed/test_split.csv
    metrics:
      - metrics.json:
          cache: false

  evaluate:
    cmd: python scripts/evaluate.py
    deps:
      - models/model.pkl
      - data/processed/test_split.csv
      - scripts/evaluate.py
    outs:
      - reports/evaluation.json:
          cache: false
```

- `train:` and `evaluate:` begin with **two spaces**, so they are inside `stages:`.
- `train` lists all four settings that the script reads.
- `evaluate` depends on two outputs of `train`. This creates the arrow between them.

The complete file is [`solution/dvc.yaml`](solution/dvc.yaml).

### 5. Draw it, then run it

```bash
dvc dag
dvc repro
dvc status
```

```text
Stage 'ingest' didn't change, skipping
Stage 'validate' didn't change, skipping
Running stage 'preprocess':
Preprocessed: 1963 clean rows
Running stage 'train':
Trained on 1570 rows: {'cv_f1_score': 0.7688}
Running stage 'evaluate':
Evaluated: {'test_rows': 393, 'accuracy': 0.8728, 'f1_score': 0.7596}
...
Data and pipelines are up to date.
```

(I shortened the output.) The test score, 0.7596, is close to the cross-validation score, 0.7688. That is a good sign: the model does about as well on new data as we expected.

### 6. Push the data first

```bash
dvc push
```

```text
1 file pushed
```

Only one file, although the project has four data files? The raw data is identical to `transactions.csv` from Day 11, and the clean and test files are identical to files from the earlier project. The storage already has these hashes. Only the model is new. (If you use an empty storage folder, you will see four.)

Why push before you tag? If the upload fails, no release exists yet that promises something it does not have.

### 7. Commit everything and tag it

```bash
git status --short --untracked-files=all
```

```text
 M dvc.yaml
?? data/processed/.gitignore
?? dvc.lock
?? metrics.json
?? models/.gitignore
?? reports/evaluation.json
?? reports/validation.json
```

Read the list: only small text files, no data. So we can add all of them:

```bash
git add dvc.yaml dvc.lock metrics.json reports data/processed/.gitignore models/.gitignore
git commit -m "Complete v1.0 pipeline"
git status --short
git tag -a v1.0 -m "First release"
```

`-a` makes an **annotated** tag, which stores the author, the date and a message. That is better for releases than the plain tag of Day 18.

### 8. Test it like a stranger

Your own folder proves little, because it contains files that you may have forgotten to share. Use a new clone:

```bash
mkdir ~/release-test && cd ~/release-test
git clone ~/ml-pipeline
cd ml-pipeline
git checkout v1.0
dvc remote modify --local storage url ~/dvc-storage
dvc pull
dvc status
```

```text
4 files fetched and 4 files added
Data and pipelines are up to date.
```

Git prints a note about a "detached HEAD". It means that you are on a tag and not on a branch, which is fine for looking around. The `--local` line is needed because the clone is in a different place, as on [Day 13](../day-13-dvc-pull/).

This is the real finish line. Everything that `v1.0` promises can be fetched, and it all fits together.

## What went wrong for me

**1. Wrong indentation.** I had written `train:` at the left edge:

```yaml
    outs:
      - data/processed/features.csv
train:
    cmd: python scripts/train.py
```

In YAML, spaces show what belongs to what. At the left edge, `train` is no longer one of the `stages`. When I put this bug back for the lesson, DVC pointed to a different place: `Expected <block end>, but found '<block mapping start>', in line 42`, which is the line with `evaluate:`. YAML errors are often reported **after** the real mistake, so also read the lines above.

**2. Guessing a name.** The code I had pasted in used `features.csv`. It sounded right. The script printed `Preprocessed: 20 clean rows`, and DVC still could not find the file. My notes end before I wrote down the real name. The name `clean.csv` in the solution comes from [KodeKloud's published solution](https://github.com/kodekloudhub/100-days-of-mlops-solutions).

**3. An incomplete commit.** The `git add` command in my lab notes names `reports/evaluation.json` but not `reports/validation.json`. When I later made such a commit and tested it in a fresh clone, DVC reported:

```text
validate:
	changed outs:
		deleted:            reports/validation.json
```

A file with `cache: false` is stored in Git or nowhere. The two new `.gitignore` files were missing as well. Step 8 finds this kind of mistake in a minute.

## Break it on purpose

Do this in the clone from step 8. Give the pipeline bad data: 600 payments with a negative amount.

```bash
python - <<'EOF'
import pandas as pd

rows = pd.read_csv("data/raw/data.csv")
rows.loc[:599, "amount"] *= -1
rows.to_csv("data/raw/data.csv", index=False)
EOF
dvc repro
```

```text
Validation: 2000 rows, valid=False
Preprocessed: 1963 clean rows
Trained on 1570 rows: {'cv_f1_score': 0.7237}
Evaluated: {'test_rows': 393, 'accuracy': 0.8626, 'f1_score': 0.7065}
```

The check found the problem, wrote `"valid": false` into its report, and the pipeline trained a model on the bad data anyway. The scores are a little lower, but nobody would raise an alarm.

Now build a real gate. First, let the check fail. Add these lines to the end of `scripts/validate.py`:

```python
if problems:
    raise SystemExit(f"Stopping: {problems}")
```

`SystemExit` with a text prints it and ends the program with exit code 1.

Second, let `preprocess` depend on the report:

```diff
   preprocess:
     deps:
       - data/raw/data.csv
       - scripts/preprocess.py
+      - reports/validation.json
```

Ask for the model only:

```bash
dvc repro train
```

```text
Validation: 2000 rows, valid=False
Stopping: ['negative amounts']
ERROR: failed to reproduce 'validate': failed to run: python scripts/validate.py, exited with 1
```

You need both changes. I tested the first one alone, with the same bad data: `dvc repro` stopped, but `dvc repro train` went past the check and trained, because DVC runs only the stages that `train` depends on.

Restore the good data with `git restore data/raw/data.csv.dvc` and `dvc checkout --force data/raw/data.csv.dvc`. After that, `dvc repro` passes the gate.

I did not add the gate to the solution file, because it shows the pipeline as the lab asked for it.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Guessing an output name | `output ... does not exist` | Read what the script writes |
| A stage at the left edge | A confusing YAML error | Two spaces before each stage name |
| Tagging before `dvc push` | The release points to data that nobody can get | Push, then tag |
| Testing only in your own folder | Forgotten files stay hidden | Test in a fresh clone |

## In real projects

- Let CI do step 8 for every release: clone, `dvc pull`, `dvc status`. A machine does not skip the boring test.
- Keep the gate at the **beginning**. Bad data is cheapest to stop before the first expensive stage.
- DVC reproduces data, code and settings. It does not record the versions of your Python libraries. Add a lockfile from [Day 3](../../01-foundations/day-03-uv-lockfile/), or a container image from [Module 6](../../06-docker/).
- Give releases new numbers. If `v1.0` has a mistake, make `v1.1`, and do not move the tag. Somebody may already use it.

## Check your understanding

<details>
<summary>1. The script printed "Preprocessed: 20 clean rows" and DVC says that the output does not exist. Where do you look first?</summary>

At the name of the file that the script really writes, with `ls` or by searching the script. The script itself finished its work.
</details>

<details>
<summary>2. Why is a stage that writes <code>"valid": false</code> to a report not a gate?</summary>

DVC does not read the meaning of a report. It looks at the exit code, which was 0, and at the dependencies, and no later stage depended on the report.
</details>

<details>
<summary>3. Which parts of the release come from Git, and which from the remote?</summary>

From Git: code, `dvc.yaml`, `dvc.lock`, settings, metrics, reports and the pointer. From the remote: the raw data, the clean data, the test split and the model.
</details>

## Exercises

1. Build the gate in your main project, commit it, and release it as `v1.1`. Test it in a fresh clone.
2. `ingest` is also a dead end in the picture. What would you change so that `validate` has to wait for it?
3. Add your own check to `validate.py`, for example "fewer than 5% missing amounts", and prove with bad data that it stops the pipeline.

## Summary

A release is a promise: with this tag, anyone gets the same code, data, settings and model. You keep it by reading names from the script and not guessing them, pushing data before you tag, committing every uncached file, and testing in a fresh clone. A check protects your model only if it can fail **and** later stages depend on it.

This is the end of Module 2.

**Next:** [Day 20](../../03-mlflow/day-20-mlflow-server/) starts Module 3, where a server keeps track of experiments for the whole team.
