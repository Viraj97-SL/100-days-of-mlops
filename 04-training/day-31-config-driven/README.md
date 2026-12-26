# Day 31: Fix a Broken Config-Driven Training Setup

**Time:** 45 minutes · **Tools:** YAML, scikit-learn, MLflow

## What you will learn

- What a model is, and what "training" means
- The difference between a parameter the model learns and a hyperparameter you choose
- Why teams keep settings in a config file instead of in the code
- How to find mistakes in a config, including the kind that causes no error

## The problem

A team trains its fraud model with one script, `train.py`. The script contains no settings. It reads all of them from a file called `train_config.yaml`: which kind of model to build, where the data is, and where to save the result.

This morning, training crashes. Nobody has touched the Python code, and the code is correct. The mistakes are in the config file.

You are done when:

1. The script finishes, using the corrected config and **unchanged** Python code
2. The trained model is saved in the project at `models/model.pkl`
3. MLflow shows one run with the settings that were used

## Theory

### What is a model?

Suppose you want to write a program that spots fraud. You could write rules yourself:

```python
if amount > 3000 and hour < 6:
    return "fraud"
```

How did you choose 3000? You guessed. **Machine learning** replaces the guess. You show a program many past payments where the answer is already known, and it finds the numbers itself. The finished set of rules is called a **model**. The process of finding them is called **training**, or **fitting**.

### Features and labels

Training data is a table. Here are two rows from the practice data:

| amount | hour | num_tx_past_day | is_fraud |
|---|---|---|---|
| 2047.77 | 3 | 9 | 1 |
| 3801.90 | 13 | 2 | 0 |

- The **features** are the columns the model may look at: the amount, the hour, and the number of payments in the past day. By tradition they are called `X`.
- The **label**, or **target**, is the answer we want to predict: `is_fraud`, where 1 means yes. By tradition it is called `y`.

Choosing between fixed answers such as yes and no is called **classification**.

### What a random forest learns

Our config asks for a random forest. It is built from **decision trees**. A tree is a list of yes/no questions. I trained a tiny one on the practice data, and it chose this first question by itself:

```mermaid
flowchart TD
  A["amount above 3048.07?"] -->|"no"| B["probably not fraud"]
  A -->|"yes"| C["probably fraud"]
```

One tree makes crude decisions. A **random forest** trains many trees, each on a slightly different random sample of the data, and combines their answers. Mistakes made by one tree are often outvoted by the others.

### Parameters and hyperparameters

Two kinds of number are easy to confuse:

| | Learned parameter | Hyperparameter |
|---|---|---|
| Who sets it | Training finds it | **You** choose it before training |
| Example | "3048.07" in the tree above | How many trees to build |
| Where it lives | Inside the saved model | In your config file |

Think of baking. The oven temperature is a hyperparameter: you set it before you start. How brown the bread becomes is the result.

Our config sets three:

- `n_estimators`: the number of trees
- `max_depth`: how many questions a tree may ask, one after another. Deeper trees can learn finer details, but may start to memorise the training data
- `random_state`: a seed, which makes the result repeatable. [Day 32](../day-32-reproducible-training/) explains it

### Why put settings in a config file?

You will change hyperparameters many times. If they are written in the Python code, then every experiment is a code change. It needs a review, and it can break something.

A **config-driven** program separates the two. The code says *how* to train. The config says *what* to train this time.

```mermaid
flowchart LR
  C["train_config.yaml: what"] --> T["train.py: how"]
  D["train.csv"] --> T
  T --> M["model.pkl"]
  T --> L["MLflow run"]
```

The price is that the config becomes part of the program. It can have bugs too, and **Python does not notice them until the moment a value is used**.

### YAML in two minutes

YAML is a text format for settings. Indentation shows which values belong together, and it must use spaces. In Python, the file becomes a dictionary of dictionaries, so `config["data"]["train_path"]` reads this:

```yaml
data:
  train_path: data/train.csv
```

YAML guesses the type of each value. These guesses cause many bugs:

| You write | Python gets |
|---|---|
| `100` | the number `100` |
| `"100"` | the **text** `'100'` |
| `yes` | `True` |
| `0.001` | the number `0.001` |
| `1e-3` | the **text** `'1e-3'` |

I checked these with PyYAML, the library used here. The last one surprises many people.

## Step by step

### 1. Prepare the folder

If this is your first lesson in this module, follow [Set up once](../README.md#set-up-once). Then:

```bash
cd ~/training-practice && source env/bin/activate
export REPO=~/100-days-of-mlops
export MLFLOW_TRACKING_URI=sqlite:///mlflow.db
cp $REPO/04-training/day-31-config-driven/start/train_config.yaml configs/
cp $REPO/04-training/day-31-config-driven/solution/train.py .
```

[`start/train_config.yaml`](start/train_config.yaml) is a broken config that I made for practice. My notes from the lab do not record which values were wrong there. This one has five mistakes. Try to find them before you read on.

### 2. Read the training script

```python
config = yaml.safe_load(Path(config_path).read_text())
params = dict(config["model"])
model = MODELS[params.pop("type")](**params)
```

- `yaml.safe_load` turns the file into a dictionary. The "safe" version reads plain data only. It cannot be tricked into running code.
- `params.pop("type")` takes the model's name out of the settings, and leaves the hyperparameters behind.
- `MODELS` is a small dictionary that links allowed names to Python classes.
- `**params` passes the rest as named arguments, as if you had typed `n_estimators=100, max_depth=5`.

```python
df = pd.read_csv(config["data"]["train_path"])
target = config["data"]["target_column"]
model.fit(df.drop(columns=[target]), df[target])
```

This loads the table and splits it into features (every column except the target) and the label. `fit` does the training.

### 3. Run it, and fix one error at a time

```bash
python train.py
```

The last line of each error message tells you what is wrong. Fix it, run again, and the next mistake appears.

| Last line of the error | Cause | Fix |
|---|---|---|
| `KeyError: 'RandomForest'` | Not a name that `MODELS` knows | `RandomForestClassifier` |
| `No such file or directory: 'data/training.csv'` | Wrong path | `data/train.csv` |
| `KeyError: "['fraud'] not found in axis"` | No column has that name | `is_fraud` |
| `'n_estimators' ... must be an int ... Got '100' instead` | The quotes made it text | `100` |

Notice how late the last one appears. The script had already loaded the data. With a large dataset, you might have waited an hour for that message.

### 4. Find the mistake that is not an error

Now the script finishes with exit code 0, which is how a program says "no error". Check the result anyway:

```bash
grep model_path configs/train_config.yaml
```

```text
  model_path: /tmp/model.pkl
```

The model went to `/tmp`, a folder for temporary files that many systems empty when they restart. (The practice folder already had a `models/model.pkl`, made by the data script, so a quick `ls` would fool you.) The corrected config is:

```yaml
model:
  type: RandomForestClassifier
  n_estimators: 100
  max_depth: 5
  random_state: 42
data:
  train_path: data/train.csv
  target_column: is_fraud
output:
  model_path: models/model.pkl
mlflow:
  experiment_name: fraud-detection
```

### 5. Check the result

```bash
python train.py
ls -l models/model.pkl
python -c "
import mlflow
runs = mlflow.search_runs(experiment_names=['fraud-detection'])
print(runs.filter(like='params.').T)"
```

The model's timestamp should be a moment ago, and MLflow should show the three hyperparameters. (You may see two runs, because the run that saved to `/tmp` was logged as well.) The full files are [`train_config.yaml`](solution/train_config.yaml) and [`train.py`](solution/train.py).

## Break it on purpose

Change one line, so that the target is a real column, but the wrong one:

```yaml
  target_column: hour
```

Run the script again. It **succeeds**. You have trained a model that predicts the hour of the day, and it uses `is_fraud` as one of its features. Ask the saved model what answers it can give:

```bash
python -c "import joblib; print(joblib.load('models/model.pkl').classes_)"
```

```text
[ 0  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23]
```

Now compare the runs in MLflow. The good run and the bad run look **identical**, because the script logs only the model settings and not the target. This is a good reason to save the whole config with every run. Put `is_fraud` back before you continue.

## Common mistakes

| Mistake | Result |
|---|---|
| Quotes around a number | It becomes text, and fails far from the real cause |
| Tabs, or uneven spaces, in YAML | The file cannot be read (`ScannerError`) |
| A misspelled setting, such as `max_dept` | `TypeError: ... unexpected keyword argument`. Many other programs ignore unknown settings without a word |
| Checking only that the script finished | A wrong path or target goes unnoticed |

## In real projects

- **Check the whole config at startup**, for example with a library called Pydantic. A mistake then fails in a second, not after an hour of training.
- **Allow only known model types**, as `train.py` does with `MODELS`. Never turn text from a config into code with `eval`, because anyone who can edit the file could then run anything.
- **Save the config file with the run** (`mlflow.log_artifact`), so you know exactly what was used.
- Keep passwords out of config files. They usually end up in Git.

## Check your understanding

<details>
<summary>1. Is <code>max_depth: 5</code> a parameter that the model learned?</summary>

No. You chose it before training, so it is a hyperparameter. The questions inside each tree, such as "is the amount above 3048.07?", are learned.
</details>

<details>
<summary>2. Why does <code>n_estimators: "100"</code> crash only after the data has been loaded?</summary>

YAML accepts it as valid text, and Python passes it along. scikit-learn checks the value inside `fit`, which runs after the data is read. Nothing looked at the type before that.
</details>

<details>
<summary>3. The program is correct and the config is valid YAML. Can training still be wrong?</summary>

Yes. `target_column: hour` is valid, points at a real column, and trains the wrong model.
</details>

## Exercises

1. Add a function to `train.py` that checks the config before loading any data. It should reject an unknown model type and a missing data file, with a clear message.
2. Log the config file as an MLflow artifact. Then repeat the `hour` experiment. Can you now tell the two runs apart?
3. Create a second config with 10 trees, and run `python train.py configs/small.yaml`. You have a new experiment with no code change.

## Summary

Training finds rules from examples. You choose the hyperparameters, and training finds the rest. A config file lets you change those choices without touching code, but it is part of the program: it can be wrong, and some mistakes cause no error at all.

**Next:** [Day 32](../day-32-reproducible-training/) asks why the same code can give a different result each time.
