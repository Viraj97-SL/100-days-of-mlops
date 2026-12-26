# Day 15: Parameterize a DVC Pipeline

**Time:** 40 minutes · **Tools:** DVC

## What you will learn

- What a hyperparameter is, and how it differs from what a model learns
- Why settings belong in a file and not in the code
- How DVC connects `dvc.yaml`, `params.yaml` and your script
- Why changing one number re-runs only one stage

## The problem

The pipeline from yesterday now gets a third stage, `train`, which builds the fraud model. The model is a **random forest**, and somebody has to decide how many trees it contains.

A colleague had that number inside the Python file. Every time they tried a new value, they edited the code, and after a week nobody could say which value had produced which model. So the team moved the number to a settings file, `params.yaml`.

But the pipeline stops before the training begins:

```text
ERROR: failed to reproduce 'train': Parameters 'n_estimators' are missing from 'params.yaml'.
```

You are done when two things work:

1. `dvc repro` runs the complete pipeline.
2. When you change the number of trees, **only** the training runs again, and DVC records the new number.

You may not change the Python files.

## Theory

### A random forest in one minute

A **decision tree** is a series of yes/no questions: "Is the amount above 2,000? Is it night?" At the end it gives an answer: fraud or not. A single tree makes many mistakes. A **random forest** builds many trees, each from a slightly different part of the data, and lets them vote. In scikit-learn, the number of trees is called `n_estimators`.

### Parameters and hyperparameters

| | Learned by the model | Chosen by you |
|---|---|---|
| Name | Parameters | **Hyperparameters** |
| Example | The question "amount above 2,000?" | "Use 100 trees" |
| When | During training | Before training |
| Where | Inside the model file | In your settings |

DVC uses the short word **params** for any setting you choose, hyperparameter or not. The size of the test set and the random seed are params too.

### Why not in the code?

If the setting is in the code, then:

- a small experiment looks like a code change, and somebody has to review it as one
- you cannot see the settings of a project in one place
- DVC sees only "the script changed", and not what changed

If the setting is in a file, then changing the number of trees is one line in one small file.

### Three files that must agree

```mermaid
flowchart LR
  P["params.yaml: n_estimators: 100"] -->|"DVC checks the name"| D["dvc.yaml: params: - n_estimators"]
  P -->|"your code reads the value"| S["train.py"]
```

- `params.yaml` holds the **value**.
- `dvc.yaml` says which stage **depends** on which name.
- `train.py` **uses** the value. Your code must open the file itself. DVC does not hand over the value.

So the name appears in three places, and all three must be the same. A computer does not guess that `num_estimators` and `n_estimators` mean the same thing.

### Finer than a file

You could list `params.yaml` under `deps`. Then every change in that file would re-run every stage that lists it. With `params:`, DVC looks at **single keys** inside the file. If the cleaning stage does not list `n_estimators`, a new number of trees does not affect it.

This saves a great deal of time in real projects, where cleaning the data may take hours.

## Step by step

You need the project from [Day 14](../day-14-dvc-pipeline/), or the [catch-up block](../README.md#starting-in-the-middle).

### 1. Copy the training stage

```bash
cd ~/fraud-detection
source ml-env/bin/activate
cp -r ~/100-days-of-mlops/02-dvc/day-15-dvc-params/start/. .
git diff dvc.yaml
```

The new part of `dvc.yaml` is:

```yaml
  train:
    cmd: python src/models/train.py
    deps:
      - data/processed/train.csv
      - src/models/train.py
    params:
      - n_estimators
    outs:
      - models/model.pkl
```

`models/model.pkl` is the trained model, saved with a Python tool that can write objects to a file. It is an output, so DVC will put it in the cache and keep it out of Git.

Look at the important lines in `src/models/train.py`:

```python
params = yaml.safe_load(Path("params.yaml").read_text())
...
model = RandomForestClassifier(n_estimators=params["n_estimators"], random_state=42)
```

The script reads the settings file into a dictionary and takes one value from it. `random_state=42` is a **seed**: it fixes the "random" choices, so the same input gives the same model.

### 2. Run it and read the error

```bash
dvc repro
```

```text
Stage 'process_data' didn't change, skipping
Stage 'split_data' didn't change, skipping
ERROR: failed to reproduce 'train': Parameters 'n_estimators' are missing from 'params.yaml'.
```

The message gives you a name and a file. So open the file:

```bash
cat params.yaml
```

```yaml
num_estimators: 100
```

The value is there, under the wrong name. (I chose this mistake for the starter file. My notes do not record what the wrong name in the lab was.)

DVC found this **before** it started the training. If it had not checked, the script would have crashed with a `KeyError`. In a pipeline with hours of work before that point, an early check is worth a lot.

### 3. Fix the name

Which side should change? The rule from the problem says that the Python files are correct, and `train.py` reads `n_estimators`. So `params.yaml` must change:

```yaml
n_estimators: 100
```

This is the whole [solution file](solution/params.yaml).

```bash
dvc repro
```

```text
Running stage 'train':
> python src/models/train.py
Trained 100 trees: {'accuracy': 0.8651, 'f1_score': 0.7558}
Updating lock file 'dvc.lock'
```

Your scores may differ a little with another version of scikit-learn. Tomorrow's lesson explains what the two scores mean.

### 4. Commit this state

```bash
git add dvc.yaml dvc.lock params.yaml src models/.gitignore
git commit -m "Add training with a tracked parameter"
```

`git status --short` now shows one leftover, `metrics.json`. The script writes this file, but the pipeline does not know about it. Leave it for tomorrow. It will cause trouble in step 6.

### 5. Change the number

Set the value to 200:

```bash
echo "n_estimators: 200" > params.yaml
dvc params diff
dvc status
```

```text
Path         Param         HEAD    workspace
params.yaml  n_estimators  100     200

train:
	changed deps:
		params.yaml:
			modified:           n_estimators
```

`dvc params diff` compares your folder ("workspace") with the last commit ("HEAD"). `dvc status` says which stage is affected. Now run:

```bash
dvc repro
grep -A2 "params:" dvc.lock
```

```text
Stage 'process_data' didn't change, skipping
Stage 'split_data' didn't change, skipping
Running stage 'train':
> python src/models/train.py
Trained 200 trees: {'accuracy': 0.8601, 'f1_score': 0.7534}

    params:
      params.yaml:
        n_estimators: 200
```

Only `train` ran, and `dvc.lock` contains the new value next to the hash of the model it produced. The question "how many trees did this model have?" now has a written answer. The repository's [tests](../../tests/test_dvc.py) check the same two facts.

### 6. Go back, and find a surprise

```bash
echo "n_estimators: 100" > params.yaml
dvc repro
```

```text
Stage 'train' is cached - skipping run, checking out outputs
```

DVC remembers earlier runs. It has seen this exact combination of data, code and settings, so it takes the finished model from the cache and does not train. This is called the **run cache**.

Now look at the scores:

```bash
cat metrics.json
```

```text
{
  "accuracy": 0.8601,
  "f1_score": 0.7534
}
```

These are the scores of the model with **200** trees, while the model on your disk has 100. DVC restored every file that it knows about. It does not know about `metrics.json`, so the old numbers stayed. Nothing warned you. [Day 16](../day-16-dvc-metrics/) repairs this.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Different names in `params.yaml` and `dvc.yaml` | The error in this lesson | Copy the name, do not retype it |
| `params.yaml` in the wrong folder | The **same** error, although the content is right | Put it next to `dvc.yaml` |
| The code reads a key that `dvc.yaml` does not list | You change the value, and nothing runs | List every key that the script reads |
| A value written in the code as well | The settings file has no effect | Read it from the file, in one place |

The third one is the dangerous one, because it is silent. I tested it: without `n_estimators` in the `params:` list, I changed the value to 5, and DVC answered `Data and pipelines are up to date`. The old model stayed.

## In real projects

- Check the values at the start of the script. DVC checks that a key **exists**, not that the value makes sense. `n_estimators: -5` or `n_estimators: "many"` passes DVC's check.
- Group the settings when the project grows. In `params.yaml` you write `train:` and below it `n_estimators: 100`. In `dvc.yaml` you then list `train.n_estimators`, or `train` for the whole group.
- Commit `params.yaml` and `dvc.lock` together. If only one of them is committed, the plan and the record disagree.

## Check your understanding

<details>
<summary>1. Why does changing <code>n_estimators</code> not run the cleaning stage again?</summary>

The cleaning stage does not list that key, and none of its files changed. DVC runs a stage only if something it depends on is different.
</details>

<details>
<summary>2. Does DVC pass the value 100 to <code>train.py</code>?</summary>

No. The script opens `params.yaml` and reads the value itself. The entry in `dvc.yaml` only tells DVC what to watch.
</details>

<details>
<summary>3. Is the random seed a hyperparameter?</summary>

You choose it before training, so it is a setting and belongs in `params.yaml`. But it should not be used to "improve" the model. If a different seed changes your score a lot, your result is unstable.
</details>

## Exercises

1. Add `max_depth` (the maximum number of questions in a row that a tree may ask) to all three files. Prove with `dvc status` that DVC watches it. Undo your work with `git restore params.yaml dvc.yaml dvc.lock src` and `dvc checkout`.
2. Remove `n_estimators` from the `params:` list, run `dvc repro`, change the value, and run it again. Compare with what I described above, then restore `dvc.yaml`.
3. Look at `split_data.py` from yesterday. It contains two settings inside the code. Which ones, and what would you have to change to move them out?

## Summary

A hyperparameter is a choice you make before training. Keep it in `params.yaml`, list its name in `dvc.yaml`, and read it in the script. DVC then knows which stages a setting affects, runs only those, and writes the value into `dvc.lock` next to the model. A key that is not listed is invisible to DVC.

**Next:** [Day 16](../day-16-dvc-metrics/) ties the scores to the model, so they can never disagree again.
