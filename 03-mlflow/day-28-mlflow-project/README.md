# Day 28: Fix a Broken MLflow Project and Re-Run It

**Time:** 35 minutes · **Tools:** MLflow Projects

## What you will learn

- What an MLflow Project is, and what its `MLproject` file contains
- How a value travels from your command to the training script
- What an entry point and an environment manager are
- How to read a long error message from the right end

## The problem

A colleague sends you a folder with a training script and says: "Run it with `mlflow run`, it does everything." You try, and it fails. You fix one thing, and it fails in a different way. Then in a third way.

The folder contains two files. `train.py` is correct: it needs four settings and will not start without them. `MLproject` is a small file that tells MLflow how to start the script, and it is wrong. It uses a flag that does not exist and leaves out three settings.

You are done when two runs succeed: one with your own values (`n_estimators=200`, `max_depth=10`), and one with the default values.

## Theory

### Why "run my script" is not enough

To repeat somebody's training, you need more than the code. You need to know which file to start, which settings it takes, which libraries it needs, and which values were used last time. Usually that lives in someone's memory.

An **MLflow Project** writes it down. It is a folder with a file called `MLproject` (no extension). Anyone can then run:

```bash
mlflow run FOLDER -P max_depth=10
```

If the script is a kitchen appliance, `MLproject` is the control panel. It has labelled buttons, sensible default positions, and wires that lead to the right parts inside. Our panel has buttons that are not connected.

### Inside the MLproject file

It is written in **YAML**, a text format where indentation shows what belongs to what.

```yaml
name: trainer

entry_points:
  train:
    parameters:
      n_estimators: {type: int, default: 100}
      max_depth: {type: int, default: 5}
    command: >-
      python train.py
      --n_estimators {n_estimators}
      --max_depth {max_depth}
```

- An **entry point** is a named way to start the project. A project can have several, for example `train` and `evaluate`.
- **`parameters`** lists the settings, with a type and a default.
- **`command`** is what MLflow runs in the terminal.
- **`{n_estimators}`** is a placeholder. MLflow replaces it with the value.
- **`>-`** means "join the following lines into one", so that a long command stays readable.

### The journey of a value

```mermaid
flowchart LR
  A["-P max_depth=10"] --> B["parameters: max_depth"] --> C["command: --max_depth {max_depth}"] --> D["train.py reads --max_depth"]
```

A value has to pass three places, and the names must agree at each. A parameter that is listed but not used in `command` is a button without a wire. MLflow does not warn you.

### Why the script demands every setting

`train.py` reads its settings with `argparse`, Python's built-in tool for command-line options:

```python
parser.add_argument("--max_depth", type=int, required=True)
```

`required=True` means "stop if this is missing". That may seem strict. Without it, the script would quietly use its own default. You would ask for depth 10, get depth 5, and never know. Here the strict version is the friendly one.

### Environment managers

The same code with other library versions may give another model. So by default, MLflow wants to build a **separate environment** for the project, like the one from [Day 1](../../01-foundations/day-01-virtual-environments/). The flag `--env-manager` says how:

| Value | Meaning |
|---|---|
| `local` | Build nothing. Use the Python that is active now |
| `virtualenv` | Build one with `venv`, and use the tool `pyenv` to get the right Python version |
| `uv` | Build one with `uv` ([Day 3](../../01-foundations/day-03-uv-lockfile/)) |
| `conda` | Build one with `conda` |

The project lists its libraries in a file such as `python_env.yaml`, and `MLproject` points to it. Ours has none, so there is nothing to build from, and `local` is a reasonable choice for practice.

## Step by step

Your [Day 20 server](../day-20-mlflow-server/) must be running, and [`MLFLOW_TRACKING_URI`](../README.md#every-time-you-open-a-new-terminal) must be set.

### 1. Get the broken project

```bash
mkdir -p trainer
cp "$REPO/03-mlflow/day-28-mlflow-project/start/MLproject" trainer/
cp "$REPO/03-mlflow/day-28-mlflow-project/solution/train.py" trainer/
cd trainer
```

[`start/MLproject`](start/MLproject) is my own broken version, with the same kinds of fault as in the lab.

### 2. First failure: which entry point?

```bash
mlflow run . --experiment-name trainer --env-manager=local
```

```text
ERROR mlflow.cli: === Could not find main among entry points ['train'] or interpret main as a runnable script. Supported script file extensions: ['.py', '.sh'] ===
```

`.` means "the current folder". You did not say which entry point to use, so MLflow looked for one called `main`. The message even lists what exists: `['train']`. Name it with `-e`:

```bash
mlflow run . -e train --experiment-name trainer --env-manager=local
```

### 3. Second failure: the flags

```text
=== Running command 'python train.py --trees 100' in run with ID '207995fdd9ab4a83bc51887de8bf6512' ===
train.py: error: the following arguments are required: --n_estimators, --max_depth, --test_size, --random_seed
```

The first line is the most useful one. It shows the **final** command, after the placeholders were filled in. Compare it with what the script wants: `--trees` is unknown, and all four required flags are missing.

### 4. Connect all four settings

Edit `command` in `MLproject`:

```yaml
    command: >-
      python train.py
      --n_estimators {n_estimators}
      --max_depth {max_depth}
      --test_size {test_size}
      --random_seed {random_seed}
```

The names after `--` must match `train.py`. The names in `{ }` must match the `parameters` list. The full file is [`solution/MLproject`](solution/MLproject).

### 5. Run it twice

```bash
mlflow run . -e train --experiment-name trainer --env-manager=local \
  -P n_estimators=200 -P max_depth=10
mlflow run . -e train --experiment-name trainer --env-manager=local
```

Look at the command line that MLflow prints for each:

```text
python train.py --n_estimators 200 --max_depth 10 --test_size 0.2 --random_seed 42
python train.py --n_estimators 100 --max_depth 5 --test_size 0.2 --random_seed 42
```

`-P` replaces a default. Everything you do not mention keeps its default.

### 6. Compare the runs

Save this as `history.py`:

```python
import mlflow

runs = mlflow.search_runs(experiment_names=["trainer"])
print(runs[["status", "metrics.accuracy", "params.n_estimators", "params.max_depth"]])
```

```bash
python history.py
```

```text
     status  metrics.accuracy params.n_estimators params.max_depth
0  FINISHED             0.900                 100                5
1  FINISHED             0.875                 200               10
2    FAILED               NaN                 100                5
```

The failed attempt is still there, and it is useful: it shows what was tried. The bigger model is not better here.

`train.py` contains no `log_param`. [`mlflow run`](solution/train.py) starts the run and logs the parameters itself, and then the script's `start_run()` joins that same run and adds the accuracy.

Go back to your main folder with `cd ..`. The [tests](../../tests/test_mlflow.py) reproduce the first error and check that the `-P` values arrive.

## What went wrong for me

**I left out `-e train`.** The instructions I followed did not mention it, and I got the "Could not find main" error from step 2.

**Then came a long traceback**, because I had not used `--env-manager=local`:

```text
INFO mlflow.utils.virtualenv: Installing python 3.12.3 if it does not exist
Traceback (most recent call last):
  ...
  File ".../mlflow/utils/virtualenv.py", line 119, in _install_python
  ...
FileNotFoundError: [Errno 2] No such file or directory: 'None'
```

The last line is misleading. I had no file called `None`. In Python, `None` means "nothing". MLflow had looked for the program `pyenv`, found nothing, and then tried to start a program with the name "nothing".

The useful clues were higher up: `virtualenv.py`, `_install_python` and the first line, "Installing python 3.12.3". MLflow was trying to install Python. That was not a problem in my project at all. With `--env-manager=local`, it stopped trying.

A **traceback** lists the calls that led to an error, with the last one at the bottom. The bottom says what went wrong. The function names above it say what the program was trying to do. You often need both.

## Break it on purpose

Give a value of the wrong type, then a name that does not exist:

```bash
cd trainer
mlflow run . -e train --experiment-name trainer --env-manager=local -P n_estimators=lots
mlflow run . -e train --experiment-name trainer --env-manager=local -P n_tree=5
cd ..
```

```text
train.py: error: argument --n_estimators: invalid int value: 'lots'
train.py: error: unrecognized arguments: --n_tree 5
```

Both errors come from `train.py`, not from MLflow. The `type: int` in `MLproject` did not stop the wrong value, and MLflow passed the unknown name on. The strict script is what protects you.

## Common mistakes

| Mistake | Result | Fix |
|---|---|---|
| No `main` entry point and no `-e` | `Could not find main` | Add `-e NAME`, or call the entry point `main` |
| A parameter that is not in `command` | The value never arrives | Use every parameter in `command` |
| Default values in both files | They drift apart, and nobody knows which one counts | Defaults in `MLproject`, `required=True` in the script |
| Forgetting `-P` before a setting | `Got unexpected extra argument` | One `-P` for each setting |

## In real projects

- **`--env-manager=local` gives up reproducibility**, which is the main reason to use a project. It suits a container whose library versions are already fixed. Elsewhere, add a `python_env.yaml` and let MLflow build the environment.
- **Keep the project in Git.** `mlflow run` also accepts the address of a Git repository, and `--version` picks a commit. Then a colleague needs one command and no copied folder.
- **Look for runs that are stuck.** When I repeated the `'None'` crash, it left a run with the status `RUNNING` that would never end. Clean such runs up, or they will confuse your searches.

## Check your understanding

<details>
<summary>1. <code>max_depth</code> is listed under <code>parameters</code> but missing from <code>command</code>. The script has <code>default=5</code> instead of <code>required=True</code>. You run with <code>-P max_depth=10</code>. What happens?</summary>

MLflow adds no flag for a listed parameter that the command does not use, so the script trains with depth 5. MLflow still records `max_depth = 10` on the run. The record is wrong and there is no error. `required=True` prevents this.
</details>

<details>
<summary>2. Where do you look first when a project fails?</summary>

At the line `Running command '...'`. It shows the exact command. If it looks wrong, the fault is in `MLproject`. If it looks right, the fault is in the script or its environment.
</details>

<details>
<summary>3. When is <code>--env-manager=local</code> a good choice?</summary>

When the current environment is already the right one and is fixed, for example inside a Docker image.
</details>

## Exercises

1. Test the answer to question 1: remove the `--max_depth` line from `command`, change `required=True` to `default=5` in your copy of `train.py`, and print `args.max_depth`.
2. Add a second entry point called `quick` that always uses 10 trees.
3. Rename `train` to `main`. Which part of the command can you now leave out?

## Summary

An `MLproject` file describes how to start a training: entry points, settings, defaults and the command. A value has to pass from `-P` through the placeholder to the script's flag, and every name must match. Read the final command that MLflow prints, and read tracebacks from both ends.

**Next:** [Day 29](../day-29-remote-artifact-store/) moves the model files to shared storage.
