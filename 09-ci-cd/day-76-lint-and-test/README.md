# Day 76: Create CI Pipeline for ML Code Linting and Testing

**Time:** 50 minutes · **Tools:** GitHub Actions or Gitea Actions, Ruff, pytest

## What you will learn

- What CI and CD are, and which problems they remove
- How branches and pull requests work together
- The five words behind every workflow file: workflow, event, job, step, runner
- How a machine decides that a check passed: the exit code

## The problem

Four people work on the fraud-detector project. The rule is: "Run the linter and the tests before you share your code."

On Friday, someone is in a hurry and forgets. Their change contains a typing mistake. On Monday, three colleagues download the latest code, and nothing works for any of them. They lose the morning finding a mistake that a tool could have found in seconds.

Nobody was careless. The rule depended on human memory, and human memory fails.

You will make the checks run automatically for every proposed change. You are done when:

- a workflow file defines two jobs, `lint` and `test`
- opening a pull request starts both of them
- both are green **before** the change is merged into the main branch

## Theory

### Branches and pull requests

A **branch** is a separate line of work in Git. The main branch, usually called `main`, holds the version that everyone trusts. You create your own branch, make changes there, and `main` stays untouched.

A **pull request** (PR) is a page on GitHub or Gitea that says: "Here are the changes on my branch. Please take them into `main`." People can read the changes and comment. Accepting the request is called **merging**.

A pull request is therefore the ideal moment for a check: the change is finished, but it has not reached anyone else yet.

### CI and CD

**Continuous integration** (CI) means that every change is combined with the shared code often, and checked by a machine each time. It answers: *is this change safe to accept?*

**CD** has two meanings:

| Term | Meaning |
|---|---|
| Continuous **delivery** | Every accepted change is made ready to release. A person decides when |
| Continuous **deployment** | Every accepted change goes to users automatically |

Days 76 to 80 are about CI. [Day 81](../day-81-release-workflow/) is about delivery.

Think of a restaurant kitchen. CI is the person who tastes every dish before it leaves the kitchen. CD is the system that carries it to the right table.

### The five words

You describe the work in a text file, and the server carries it out. The words are the same in GitHub Actions and Gitea Actions:

| Word | Meaning | In our file |
|---|---|---|
| **Workflow** | One file that describes automatic work | `ci.yml` |
| **Event** | What starts it | A pull request, or a push |
| **Job** | A group of steps on one machine | `lint`, `test` |
| **Step** | One command, or one ready-made action | `ruff check src tests` |
| **Runner** | The machine that does the job | `ubuntu-latest` |

```mermaid
flowchart LR
  E["Event: pull request"] --> W["Workflow: CI"]
  W --> L["Job: lint, on runner 1"]
  W --> T["Job: test, on runner 2"]
  L --> S["Green or red mark on the pull request"]
  T --> S
```

Two facts explain most beginner problems:

1. **On GitHub, every job starts on a clean machine.** Your code is not there, and neither are your libraries. Each job must fetch and install what it needs. A company's own runner may keep files between jobs, so do not rely on either.
2. **Jobs run side by side** unless you say otherwise. Steps inside one job run in order.

### How does a machine know that a check failed?

Every program returns a number when it ends, called the **exit code**. Zero means success. Anything else means failure. You can see it with `echo $?`, which prints the exit code of the last command.

CI does not read the output of your tests. It only looks at this number. When a step returns something other than 0, the job stops and turns red. A script that prints "FAILED" but returns 0 is green.

### Linting and testing find different things

A **linter** reads your code without running it. It finds unused imports, unknown names and untidy style. A **test** runs your code and compares the result with what you expect.

Linting is fast, but it cannot know whether the answer is right. Testing can, but only for cases you wrote. You want both.

### YAML in two minutes

Workflow files use **YAML**, a format for settings. It has two building blocks:

```yaml
name: CI            # a key and its value
steps:              # a key that holds a list
  - name: First     # a dash starts a list item
    run: echo one   # same item: lined up under "name"
  - name: Second
    run: echo two
```

Spaces at the start of a line, called **indentation**, are not decoration. They say what belongs to what. If the dashes above moved to the far left, the file would mean something else or fail to load. Use two spaces per level, and never tabs.

## Step by step

### 1. Set up the practice project

[`start/`](start/) contains a small project that trains a model. It has no tests and no workflow yet. From the root folder of this repository:

```bash
cp -r 09-ci-cd/day-76-lint-and-test/start ~/fraud-detector
cp practice/make_data.py ~/make_data.py
cd ~/fraud-detector
python3 -m venv .venv && source .venv/bin/activate
pip install ruff pytest pandas scikit-learn joblib matplotlib
python ~/make_data.py .
python3 -m src.train
```

The last command trains the model and prints its scores:

```text
{'accuracy': 0.875, 'recall': 0.545}
```

### 2. Write two tests

Create the folder with `mkdir tests`, then create `tests/test_train.py`:

```python
from src.train import evaluate, load, train

X, y = load("data/train.csv")


def test_training_is_repeatable():
    first, second = train(X, y), train(X, y)
    assert (first.predict(X) == second.predict(X)).all()


def test_scores_are_between_0_and_1():
    scores = evaluate(train(X, y), X, y)
    assert all(0 <= value <= 1 for value in scores.values())
```

pytest runs every function whose name starts with `test_`. `assert` means "this must be true"; if it is not, the test fails.

### 3. Run the checks yourself first

Waiting for a server to tell you about a typing mistake is slow. Always try the exact commands on your own computer first:

```bash
ruff check src tests
echo $?
python3 -m pytest tests -v
echo $?
```

```text
All checks passed!
0
...
tests/test_train.py::test_training_is_repeatable PASSED                  [ 50%]
tests/test_train.py::test_scores_are_between_0_and_1 PASSED              [100%]
============================== 2 passed in 0.96s ===============================
0
```

Why `python3 -m pytest` and not `pytest`? The longer form adds the current folder to the places where Python looks for code. In this project, plain `pytest tests` stops with `ModuleNotFoundError: No module named 'src'`.

### 4. Put the project online

Create an empty repository on GitHub named `fraud-detector`, without a README. Then:

```bash
git init -b main
git add .
git commit -m "Add fraud-detector project"
git remote add origin https://github.com/YOUR-NAME/fraud-detector.git
git push -u origin main
```

The project includes its small, made-up data files, because the runner needs them. Real data does not belong in Git; [Day 11](../../02-dvc/day-11-track-dataset/) shows what to do instead.

### 5. Write the workflow

Create a branch, because you are going to propose this change like any other:

```bash
git switch -c add-ci
mkdir -p .github/workflows
```

Create `.github/workflows/ci.yml`. The first part says **when** to run:

```yaml
name: CI

on:
  pull_request:
    branches: [main]
  push:
    branches: [main]
```

- `pull_request` runs the checks when someone opens or updates a PR that targets `main`.
- `push` to `main` runs them again after the merge. Two changes can each be fine alone and still break when combined.

The second part says **what** to run:

```yaml
jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Install Ruff
        run: pip install --break-system-packages ruff
      - name: Run Ruff
        run: ruff check src tests
```

- `runs-on` chooses the type of runner.
- `uses` runs a ready-made **action**. `actions/checkout` downloads your code to the runner. Without it, the machine is empty.
- `run` runs a normal terminal command.
- `--break-system-packages` lets pip install into the system's own Python. [Day 1](../../01-foundations/day-01-virtual-environments/) told you never to do that on your computer. Here it is acceptable when the runner is thrown away afterwards.

The third part is the `test` job:

```yaml
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Install test dependencies
        run: pip install --break-system-packages pytest numpy scikit-learn joblib
      - name: Run pytest
        run: python3 -m pytest tests -v
```

The lab's version is [`solution/ci.yml`](solution/ci.yml). It installs only `pytest`. Our practice project trains a real model, so it also needs the libraries for that.

### 6. Open the pull request

```bash
git add .
git commit -m "Add CI workflow"
git push -u origin add-ci
```

On GitHub, open the repository and choose **Compare & pull request**, then create it. Near the bottom of the PR page, two checks appear: `lint` and `test`. Select **Details** next to one to read its output line by line.

When both are green, merge the pull request. The same checks now run once more on `main`.

## Break it on purpose

A check that has never failed proves nothing. On a new branch, add an unused `import os` as the first line of `tests/test_train.py`, then run the linter:

```text
F401 [*] `os` imported but unused
 --> tests/test_train.py:1:8
...
Found 2 errors.
```

The exit code is 1. Push it and open a PR: `lint` turns red, and `test` stays green, because the code still works. Now you know that your gate can close.

You will also notice that GitHub still offers to merge. A red check is only advice until you complete [Day 84](../day-84-branch-protection/).

## What went wrong for me

I followed the instructions for this day while the lab for the next day was open. They told me to rename a template file, and I got:

```text
cat: .gitea/workflows/ci.yml.template: No such file or directory
```

The clue was there: the project already had a `ci.yml` with **three** jobs. When a project does not look like its description, stop and ask whether you are in the right place. I did not, and it cost me a lot of time on [Day 77](../day-77-data-quality-job/). My notes contain no output from a finished run of this day.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Wrong folder or file ending | Nothing runs, with no error | `.github/workflows/`, ending in `.yml` or `.yaml` |
| No `checkout` step | "File not found" for your own files | Make it the first step |
| Forgetting that the runner is empty | `ModuleNotFoundError` | Install everything the job needs |
| `pytest \|\| true` | Always green | Let the command fail |
| `pytest \| tee log.txt` | Can hide a failure: the pipe returns the exit code of `tee` | Add `set -o pipefail` before it |

## In real projects

- Pin the versions of your tools, for example `ruff==0.6.9`. Otherwise a new release can turn every open pull request red on the same morning.
- Use `actions/setup-python` to choose the Python version, so CI matches production.
- Keep CI fast. People stop waiting for slow checks, and then they stop reading them.
- Give the workflow as few rights as possible. On GitHub, `permissions: contents: read` is enough here.

## Check your understanding

<details>
<summary>1. Your tests pass on your laptop and fail in CI with <code>ModuleNotFoundError: pandas</code>. Why?</summary>

You installed pandas on your laptop long ago. The runner is a different machine, and the job never installs it. CI has found a missing entry in your list of dependencies.
</details>

<details>
<summary>2. Why run the checks on <code>main</code> again after they passed on the pull request?</summary>

Another change may have been merged in the meantime. Each was fine alone, but the combination was never tested.
</details>

<details>
<summary>3. A script prints "3 errors found" and the job is green. What is wrong?</summary>

The script returns exit code 0. CI looks only at that number. The script must end with a different one, for example with `sys.exit(1)`.
</details>

## Exercises

1. Add a third step to `lint` that runs `ruff format --check src tests`. What does it catch that `ruff check` does not?
2. Make a test fail on purpose, push it, and find the exact failing line in the log on the website.
3. Remove the `checkout` step on a test branch. Predict the error before you look.

## Summary

CI runs your checks on a separate machine for every change, so quality no longer depends on memory. A workflow reacts to an event and runs jobs made of steps on runners, and the exit code decides between green and red. Try the commands locally first, then let the server enforce them.

**Next:** [Day 77](../day-77-data-quality-job/) starts with a red check and finds out why.
