# Day 48: Enforce a Data-Quality Checkpoint as a Blocking CI Gate

**Time:** 40 minutes · **Tools:** Gitea Actions or GitHub Actions, Great Expectations

## What you will learn

- What CI is, and how a job decides between green and red
- What an exit code is, and why a gate depends on it
- Three ways to turn a real check into decoration
- Why a red job alone still does not stop a merge

## The problem

The team has good data checks ([Day 46](../day-46-data-quality-expectations/)). But somebody has to remember to run them. Last week somebody forgot, and a file with bad rows went into the project.

There is an automatic job for this, called "data-quality". Every change to the project shows a green tick next to it. Everyone felt safe.

Then you open the job's file and read it:

1. Download the project.
2. Install Great Expectations.
3. (End of file.)

The job installs the tool and **never runs it**. It has checked nothing since it was created. The green tick meant "the installation worked".

You must add the missing step, in such a way that bad data makes the job fail and blocks the change.

## Theory

### What is CI?

**CI** stands for continuous integration. A server watches your repository. Each time somebody proposes a change, it takes a fresh, empty machine, downloads the project, and runs the commands that you wrote in a file.

The proposed change is a **pull request**. Putting it into the main version is a **merge**. The file with the commands is a **workflow**:

| Word | Meaning |
|---|---|
| **Workflow** | The whole file. It says when to run, and what |
| **Job** | A group of steps on one machine |
| **Step** | One command, or one ready-made action |
| **Runner** | The machine that does the work |

GitHub calls its system GitHub Actions. The lab used **Gitea**, which you can host yourself. Its workflow files are nearly the same.

### Exit codes: how a program says "it went wrong"

A CI server does not understand your output. It does not read "FAILED". It looks at one number.

When a program ends, it hands back an **exit code**:

- **0** means success
- **anything else** means failure

You can see it with `echo $?`. If a step's command returns 0, the step is green. If not, the step is red, the steps after it are skipped, and the job is red.

So a check that prints "3 rules failed" and ends with 0 is a **green** check.

### A gate, or a sign?

A gate stops you. A sign asks you to stop. In CI the difference is often a few characters:

| Written in the workflow | What happens on bad data |
|---|---|
| `run: python check.py data.csv` | The step fails. This is a **gate** |
| `run: python check.py data.csv \|\| true` | `\|\| true` means "if it fails, run `true`", which always returns 0. A **sign** |
| `continue-on-error: true` | The step fails, and the job goes on as if it had not. A **sign** |

Such lines are often added for one urgent day, and then nobody removes them.

### Red is not yet blocked

A red job is a message on the pull request. By default, you can still press the merge button. To make the job **required**, you must turn on a setting in the repository, called **branch protection**. [Day 84](../../09-ci-cd/day-84-branch-protection/) shows how.

```mermaid
flowchart LR
  A["Bad data"] --> B["Script exits with 1"] --> C["Step fails"] --> D["Job is red"] --> E["Merge blocked"]
```

Each arrow can be broken on its own. A gate needs all of them.

## Step by step

### 1. The missing step

The workflow from the lab, with the step added, is [`solution/data-quality.yml`](solution/data-quality.yml):

```yaml
on:
  pull_request:
    branches: [main]
  push:
    branches: [main]
```

`on` says when to run: for every pull request into `main`, and again after each change to `main`.

```yaml
jobs:
  data-quality:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Install Great Expectations
        run: pip install --break-system-packages great_expectations pandas numpy
      - name: Run data quality gate
        run: python3 -m src.gx_run
```

- `actions/checkout` downloads the project to the runner. Without it, the machine is empty.
- `--break-system-packages` lets pip install into the system's own Python. On your laptop you should never do this. A runner is thrown away afterwards, so it does no harm there.
- `python3 -m src.gx_run` is **the line that was missing**. It runs the file `src/gx_run.py`, which checks the data and ends with an error code if a rule fails.

`src/gx_run.py` belongs to the lab and is not included here. The script from Day 46 can do the same job.

### 2. Test the exit code before you trust the gate

You do not need a CI server for the most important test. Go to the `~/quality` folder from Days 46 and 47:

```bash
python check_transactions.py transactions.csv > /dev/null 2>&1; echo $?
python check_transactions.py drifted.csv > /dev/null 2>&1; echo $?
```

```text
0
1
```

`> /dev/null 2>&1` hides all output, because now we want to see only what CI sees. Good data gives 0, bad data gives 1. The script can be a gate.

### 3. Build your own gate on GitHub

Create a new repository with this content:

```text
my-gate/
├── .github/workflows/data-quality.yml
├── check_transactions.py
└── data/transactions.csv
```

The workflow file:

```yaml
name: Data Quality

on:
  pull_request:
    branches: [main]
  push:
    branches: [main]

jobs:
  data-quality:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Install Great Expectations
        run: pip install great_expectations==1.25.0 pandas
      - name: Run data quality gate
        run: python check_transactions.py data/transactions.csv
```

There are three differences from the lab. GitHub looks in `.github/workflows/`, while the lab used `.gitea/workflows/`. `setup-python` installs a separate Python, so the `--break-system-packages` option is not needed. And the version of Great Expectations is fixed.

I ran the lab's version on Gitea. I have not run this adapted file on GitHub.

### 4. Prove that it blocks

A gate is only proven when it stops something. Make a branch, add a bad row, and open a pull request:

```bash
git switch -c test-bad-data
echo "-347.22,9,1,0" >> data/transactions.csv
git commit -am "Test: add a bad row"
git push -u origin test-bad-data
```

The job should be red, and its log should show the `FAIL` line with the value. Then close the pull request without merging, and delete the branch.

A gate that you have only seen green could be the empty job from the start of this lesson.

### 5. Make it required

In the repository's settings, protect the branch `main` and choose `data-quality` as a required check. [Day 84](../../09-ci-cd/day-84-branch-protection/) explains each option.

## Break it on purpose

See for yourself how easily the error disappears. In `~/quality`:

```bash
bash -c 'python check_transactions.py drifted.csv || true' > /dev/null 2>&1; echo $?
bash -c 'python check_transactions.py drifted.csv | cat' > /dev/null 2>&1; echo $?
bash -c 'python check_transactions.py drifted.csv; echo done' > /dev/null 2>&1; echo $?
```

```text
0
0
0
```

Three times 0, with bad data every time:

- `|| true` replaces the failure with a success.
- With a pipe (`|`), the shell returns the code of the **last** program. `cat` was successful. People do this to save a log with `| tee log.txt`.
- With `;`, the last command also decides. `echo` was successful.

For pipes there is a repair, `set -o pipefail`, which means "fail if any part fails":

```bash
bash -c 'set -o pipefail; python check_transactions.py drifted.csv | cat' > /dev/null 2>&1; echo $?
```

```text
1
```

## Common mistakes

| Mistake | Result |
|---|---|
| Installing the tool and not running it | Always green |
| `continue-on-error: true` or `\|\| true` | Always green |
| A script that prints "FAILED" and exits with 0 | Always green |
| Sending the output through `tee` without `pipefail` | Always green |
| Not marking the job as required | Red, but it can be merged |

Notice that four of the five look **green**. That is why you must test with bad data.

## In real projects

- **Make the job a required check.** Otherwise a hurried colleague can merge past it.
- **This checks only the data stored in the repository.** The data that arrives tonight never goes through a pull request. Run the same script again as the first step of every training run.
- **Fix the version of Great Expectations**, as in step 3. Without a version, you get the newest one each time. One day a new release changes something, and every pull request fails for a reason that has nothing to do with it.
- **Test the gate again after changing the workflow.** Keep a small bad file in the project, and add a step that expects the check to fail on it.

## Check your understanding

<details>
<summary>1. A job's log says "2 rules FAILED", and the job is green. What do you look at first?</summary>

The exit code. The script probably prints the failure but ends with 0, or the command is followed by `|| true` or a pipe.
</details>

<details>
<summary>2. What is the difference between a red job and a blocked merge?</summary>

A red job is information. The merge is blocked only if branch protection names that job as a required check.
</details>

<details>
<summary>3. Somebody asks to add <code>continue-on-error: true</code> "only until Friday". What do you suggest instead?</summary>

Find out why the check fails. If the rule is wrong, correct the rule in a normal pull request (Day 47). If the data is wrong, repair the data. Switching the gate off hides every other problem as well.
</details>

## Exercises

1. Write `test_gate.sh`: it runs the check on `drifted.csv` and exits with 0 only if the check **failed**. Why is this useful in CI?
2. Look at a workflow in a project that you use. For each check, find out whether it can really stop a merge.

## Summary

CI decides between green and red with one number, the exit code. A gate needs a step that runs the check, an exit code that nobody hides, and a repository setting that makes the job required. Prove a gate by sending bad data through it.

**Next:** [Day 49](../day-49-secrets-quality-capstone/) joins secrets, data checks and a model release.
