# Day 37: Fix a Four-Stage Training Pipeline's Inter-Stage Wiring

**Time:** 45 minutes · **Tools:** pandas, scikit-learn, MLflow

## What you will learn

- What a pipeline is, and how its stages pass work to each other
- What an exit code tells you, and what it does not
- How to find a bug that causes no error, using row counts and column names
- How to record a whole pipeline as one MLflow run

## The problem

A training pipeline has four stages. The first one cleans the data. The second adds a new, helpful column. The third trains the model, and the fourth measures it.

It runs every night, and every night it says "completed". Then someone asks a simple question: "Did the new column improve the model?" You look closer, and find that the model has **never seen** the new column. The second stage also ignored the cleaned data and worked on the raw file. For all this time, its work went nowhere.

There was no error message. A second problem made it harder to notice: nothing about the runs was recorded in MLflow.

You are done when:

1. The number of rows after the second stage equals the number after cleaning, and both are smaller than in the raw file
2. The model trains on data that contains the new column, `amount_log`
3. One MLflow run holds the settings and the final scores

## Theory

### A pipeline is a relay race

A **pipeline** is a list of steps where each step uses the result of the one before. Here each stage reads a file, does its work, and writes a new file:

```mermaid
flowchart LR
  R["raw"] --> P["preprocess"] --> C["processed"] --> F["featurize"] --> X["features"] --> T["train"] --> E["evaluate"]
  R -.->|"bug 1"| F
  C -.->|"bug 2"| T
```

The file is the baton in the relay. The dotted lines show the two bugs: a runner picked up an old baton that was still lying on the ground. They ran perfectly well, but with the wrong one.

| Stage | What it does |
|---|---|
| `preprocess` | Removes payments below 50, and repeated rows |
| `featurize` | Adds `amount_log`, a new feature |
| `train` | Splits the data, trains the model, and saves the test part |
| `evaluate` | Scores the model on the saved test part |

### What is feature engineering?

**Feature engineering** means making new columns that help the model. `amount_log` is the logarithm of the amount. A logarithm shrinks large numbers much more than small ones:

| amount | `log1p(amount)` |
|---|---|
| 50 | 3.9 |
| 500 | 6.2 |
| 4,000 | 8.3 |

The step from 50 to 500 becomes larger than the step from 500 to 4,000. This helps models that add up weights, such as logistic regression, because a few huge payments no longer dominate. `log1p` means "add 1, then take the logarithm", so that an amount of 0 causes no problem.

### Exit code 0 does not mean "correct"

When a program ends, it gives the system a number, the **exit code**. 0 means "no failure", and any other number means "something failed". Tools such as Make and CI systems only look at this number.

But a program fails only when something is **impossible**: a file is missing, or a column does not exist. Reading the wrong file is quite possible. All the files were there, and they had almost the same columns. So the exit code was 0, honestly and uselessly.

This is called a **silent failure**. It is more dangerous than a crash, because a crash gets repaired the same day.

### Invariants: facts that must be true

How do you catch something that does not announce itself? Write down facts that must be true if the pipeline is right, then check them. Such a fact is called an **invariant**.

- Adding a column does not change the number of rows. So `features` must have as many rows as `processed`.
- Cleaning removes something here. So both must be smaller than `raw`.
- The model needs `amount_log`. So the training data must have that column.

These checks take a second and need no knowledge of the model.

## Step by step

### 1. Prepare the folder

See [Set up once](../README.md#set-up-once), then:

```bash
cd ~/training-practice && source env/bin/activate
export REPO=~/100-days-of-mlops
export MLFLOW_TRACKING_URI=sqlite:///mlflow.db
cp $REPO/04-training/day-37-pipeline-wiring/solution/pipeline.py .
cp $REPO/04-training/day-37-pipeline-wiring/solution/pipeline_config.yaml configs/
```

The lab had one script per stage. I combined them into one file, so that the chain is easy to follow.

This pipeline replaces `models/model.pkl` with a model that expects four features. If you go back to Day 33 later, run `make_data.py` again first.

### 2. Put the first bug back

To see the problem, you need the broken version. In `featurize`, change the input:

```bash
sed 's/\["processed_path"\])  # was raw_path/["raw_path"])/' pipeline.py > broken.py
diff pipeline.py broken.py
python broken.py; echo "exit code: $?"
```

```text
[pipeline] preprocess
[pipeline] featurize
[pipeline] train
[pipeline] evaluate
exit code: 0
```

`$?` holds the exit code of the last command. By every sign this program gives, it worked.

### 3. Count the rows

```bash
wc -l data/raw/train.csv data/processed/train_clean.csv data/features/features.csv
```

`wc -l` counts lines. Each file has one extra line, the header.

```text
  201 data/raw/train.csv
  199 data/processed/train_clean.csv
  201 data/features/features.csv
```

Cleaning removed 2 rows, and then they **came back**. Adding a column cannot create rows, so `featurize` did not read the cleaned file. You have found the bug without reading any code.

### 4. Fix the wiring

| Stage | Read | Should read |
|---|---|---|
| `featurize` | Raw data | Processed data |
| `train` | Processed data | Features |

In the code, each stage takes its input path from the config:

```python
def featurize(config: dict) -> None:
    df = pd.read_csv(config["data"]["processed_path"])  # was raw_path
    df["amount_log"] = np.log1p(df["amount"])
    save(df, config["data"]["features_path"])


def train(config: dict) -> None:
    df = pd.read_csv(config["data"]["features_path"])  # was processed_path
```

The rule is easy to check: **what one stage writes, the next one reads.**

### 5. Record the pipeline as one run

```python
with mlflow.start_run(run_name="full-pipeline"):
    model = config["model"]
    mlflow.log_param("model_type", model["type"])
    ...
    for stage in (preprocess, featurize, train, evaluate):
        print(f"[pipeline] {stage.__name__}")
        stage(config)
    report = Path(config["output"]["report_path"]).read_text()
    mlflow.log_metrics(json.loads(report))
```

The settings are logged **before** the stages, so that you still have them if a stage crashes. The scores come after, because they do not exist until the last stage has finished. All four stages share one run, so one line in MLflow tells the whole story.

### 6. Run it and check the facts

```bash
python pipeline.py
wc -l data/raw/train.csv data/processed/train_clean.csv data/features/features.csv
head -1 data/features/test.csv
```

```text
  201 data/raw/train.csv
  199 data/processed/train_clean.csv
  199 data/features/features.csv
amount,hour,num_tx_past_day,is_fraud,amount_log
```

The last two counts match, and `amount_log` is there. The full files are [`pipeline.py`](solution/pipeline.py) and [`pipeline_config.yaml`](solution/pipeline_config.yaml).

## What went wrong for me

When I added the MLflow logging, I wrote `config["model"]["model_type"]`. The key in the config was `type`. I had mixed up the name I wanted **in MLflow** with the name used **in the file**. In `log_param("model_type", config["model"]["type"])`, the first is a label that you choose, and the second must match the config exactly.

This one is a `KeyError`, so Python points at it at once. Compare that with the wiring bug: the small mistake was loud, and the big one was silent.

## Break it on purpose

Now put only the second bug back, so that `train` reads the processed file. The row counts all match, because both files have 199 lines. Only the **column names** show the problem: `amount_log` is missing from `data/features/test.csv`. One check is not enough.

Could the scores have warned you? This is what I measured:

| Version | Accuracy | F1 | ROC AUC |
|---|---|---|---|
| Correct | 0.850 | 0.700 | 0.937 |
| Bug 1: `featurize` reads raw | 0.825 | 0.667 | **0.947** |
| Bug 2: `train` skips the features | 0.850 | 0.700 | 0.934 |

No. One broken version even has the best AUC, and the other matches the correct one in two scores out of three. (`amount_log` hardly helps a random forest, because trees only ask "above or below?", and a logarithm keeps the order.) You cannot find this kind of bug by looking at the scores.

The [tests](../../tests/test_training.py) check the row counts, then put bug 1 back and confirm that the pipeline still exits successfully.

## Common mistakes

| Mistake | Result |
|---|---|
| Trusting "completed" | Silent failures live for months |
| Old files left from the last run | A stage finds *something* to read, so a missing step goes unnoticed |
| Checking only row counts | A missing column gets through |
| One MLflow run per stage, with no link | Nobody can match the settings with the scores |

## In real projects

- **Let each stage check its input.** `train` could stop if `amount_log` is missing. The check belongs where the data is used.
- **Pass results directly from one stage to the next where you can**, as function arguments. Shared file paths are easy to mix up.
- **Use a tool that knows the links.** [DVC](../../02-dvc/day-14-dvc-pipeline/) asks you to list the inputs and outputs of each stage, and can draw the graph. A stage that nobody reads from is then visible.
- **Log the row count of every stage** as a metric. A sudden change tells you that something upstream has moved.

## Check your understanding

<details>
<summary>1. Why did the wrong input cause no error?</summary>

Because the file existed and had the columns the code needed. Programs fail on impossible operations, not on wrong intentions.
</details>

<details>
<summary>2. <code>processed</code> has 199 lines and <code>features</code> has 201. What do you know for certain?</summary>

The features were not made from the processed file. Adding a column never adds rows.
</details>

<details>
<summary>3. Deleting all generated files before each run would not fix the wiring. What would it help with?</summary>

It would reveal a stage that reads a file before anyone has made it, because old copies would no longer hide the problem. Here, both bugs would remain, because the files they read are made earlier in the same run.
</details>

## Exercises

1. Add a check to `train` that stops with a clear message if `amount_log` is missing. Then put bug 2 back. What is the exit code now?
2. Rewrite the first two stages so that `preprocess` returns a table and `featurize` receives it as an argument. Is bug 1 still possible?
3. Log the number of rows after each stage to MLflow.

## Summary

A pipeline is only as good as the links between its stages, and a wrong link does not crash. Exit code 0 means "nothing failed", not "the result is right". Write down the facts that must be true, such as row counts and column names, and check them on every run.

**Next:** [Day 38](../day-38-parallel-training/) tries to make training faster, and measures whether it worked.
