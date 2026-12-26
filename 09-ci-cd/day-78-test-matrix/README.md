# Day 78: Parallelise Tests via a Gitea Actions Matrix Strategy

**Time:** 35 minutes · **Tools:** GitHub Actions or Gitea Actions, pytest

## What you will learn

- What a matrix is, and how one job becomes several
- What `fail-fast` does, and when to turn it off
- Why running in parallel is not free, and not always faster
- Why a careless find-and-replace is dangerous in a workflow file

## The problem

The fraud-detector project has three test files:

| File | Checks |
|---|---|
| `tests/test_train.py` | The training code |
| `tests/test_data_quality.py` | The data |
| `tests/test_model_contract.py` | The promises that the model makes to its users |

One job called `test` runs all of them, one after the other. This has two costs. Every pull request waits for the sum of all three. And when the check turns red, it says only "test failed", so someone must open the log to learn which part is broken.

You will change the job so that each file runs in its own job, at the same time. You are done when a pull request shows three separate test checks, all green, while `lint` is unchanged and the job is written **only once** in the file.

## Theory

### One after another, or side by side

Running tasks one after another is called **serial**. Running them at the same time is called **parallel**. Imagine three suites that take 5, 3 and 4 minutes:

- serial: 5 + 3 + 4 = **12 minutes**
- parallel: as long as the slowest one, **5 minutes**

It is like a supermarket. With one till, everybody waits in one queue. With three tills, you wait only for the slowest customer in front of you.

### The simple solution, and its problem

You could copy the `test` job three times and change the file name in each copy. It works, until someone adds a library to two of the copies and forgets the third. Copied code drifts apart.

### A matrix

A **matrix** is a list of values. The server creates one copy of the job for each value, and fills it in. You write the job once:

```yaml
strategy:
  matrix:
    suite: [train, data_quality, model_contract]
```

```mermaid
flowchart LR
  J["Job: test"] --> A["suite = train"]
  J --> B["suite = data_quality"]
  J --> C["suite = model_contract"]
```

If you know Python, this is a `for` loop. The name `suite` is my choice, like the name of a loop variable. Each copy is often called a **cell** of the matrix.

Inside the job, `${{ matrix.suite }}` is replaced by the value. The form `${{ ... }}` is called an **expression**. The server works it out before the command runs, so the runner's terminal sees normal text:

```text
written:  python3 -m pytest tests/test_${{ matrix.suite }}.py -v
runs as:  python3 -m pytest tests/test_train.py -v
```

### More than one list

With two lists, you get every combination. This creates 3 × 2 = 6 jobs:

```yaml
matrix:
  suite: [train, data_quality, model_contract]
  python: ["3.11", "3.12"]
```

Libraries use this to test many Python versions. Notice how fast it grows: a third list with three values would give 18 jobs. The quotes matter too. Without them, YAML reads `3.10` as the number `3.1`.

### Fail-fast

By default, when one cell fails, the server **cancels** the cells that are still running. This is called **fail-fast**. It saves computer time.

But it also hides information. Suppose that both the data and the model contract are broken. With fail-fast, you may see only the first problem, fix it, push, wait, and then meet the second.

| Setting | Good when |
|---|---|
| `fail-fast: true` (default) | All cells test the same thing, such as many Python versions |
| `fail-fast: false` | Each cell tests something different, as here |

### Parallel has a price

1. **Every cell starts from zero.** Each one downloads the code and installs the libraries again. If installing takes 2 minutes and the tests take 5 seconds, three cells do 6 minutes of installing to save 10 seconds.
2. **You need enough runners.** A runner has a limit on how many jobs it takes at once. If you have your own runner with a limit of one, the cells wait in line, and nothing gets faster.

A clearer result is still a good reason to split. Do not expect speed for free.

## Step by step

### 1. Write the third test file

Continue in the project from Day 76, on a new branch:

```bash
git switch main && git pull
git switch -c add-test-matrix
```

Create `tests/test_model_contract.py`:

```python
import numpy as np

from src.train import load, train

model = train(*load("data/train.csv"))
PAYMENTS = np.array([[3500, 23, 8], [20, 12, 1]])


def test_takes_three_features():
    assert model.n_features_in_ == 3


def test_answers_are_0_or_1():
    assert set(model.predict(PAYMENTS)) <= {0, 1}


def test_large_night_payment_is_riskier():
    risky, safe = model.predict_proba(PAYMENTS)[:, 1]
    assert risky > safe
```

`PAYMENTS` holds two payments: a large one at 23:00 after eight others that day, and a small one at noon. The last test checks common sense: the first must look riskier. A model can have a good score and still fail this.

### 2. Try each suite alone

```bash
for suite in train data_quality model_contract; do
  python3 -m pytest "tests/test_$suite.py" -q
done
```

This loop is the matrix, run by hand and in series. Each suite must pass **alone**, because each cell has its own machine.

### 3. Change the job

Remove the separate `data-quality` job from Day 77, because the matrix now covers it. Then replace the `test` job:

```yaml
  test:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false # let every suite finish, so one push shows every failure
      matrix:
        suite: [train, data_quality, model_contract]
    steps:
      - uses: actions/checkout@v4
      - name: Install test dependencies
        run: pip install --break-system-packages pytest pandas numpy scikit-learn joblib
      - name: Run ${{ matrix.suite }} tests
        run: python3 -m pytest tests/test_${{ matrix.suite }}.py -v
```

- `strategy` belongs to the job, so it is level with `runs-on` and `steps`.
- The install line covers all three suites. Every cell runs the same steps, so every cell installs everything.
- The expression also works in the step's name, which makes the log easier to read.

The complete file, including the unchanged `lint` job, is [`solution/ci.yml`](solution/ci.yml).

### 4. Check that every value has a file

A value without a file gives a red job with "file or directory not found". The opposite is worse: a **file without a value** is never tested, and nobody notices. Compare the two:

```bash
ls tests/test_*.py
grep "suite:" .github/workflows/ci.yml
```

### 5. Look at the difference, then push

```bash
git diff
git add .
git commit -m "Run each test suite in its own job"
git push -u origin add-test-matrix
```

Open a pull request. GitHub shows one check per cell: `test (train)`, `test (data_quality)` and `test (model_contract)`.

## What went wrong for me

I did not edit the file by hand. I pasted a small script that searched for every `run:` line containing the word `pytest` and replaced it. But two lines contain that word:

```yaml
run: pip install --break-system-packages pytest pandas numpy scikit-learn joblib
run: python3 -m pytest tests -v
```

The script replaced **both**. The step that installs the libraries was gone, and the tests would have run twice, on a machine without pytest. The result was still valid YAML, so the format check said `YAML OK`.

`git diff` saved me, because it showed the `pip install` line with a minus sign:

```text
-      - name: Install pytest + runtime deps
-        run: pip install --break-system-packages pytest pandas numpy scikit-learn joblib
```

I had not pushed yet. Valid YAML is not the same as a correct workflow, so read the diff every time. My notes end here and do not include the final green run.

## Break it on purpose

See for yourself what `fail-fast` changes:

1. On a test branch, add the row `120.5,25,1,0` to `data/train.csv`, so the data suite fails.
2. Push with `fail-fast: false` and look at the three cells.
3. Change it to `true`, push again and compare. The other cells may be cancelled. If they were quicker than the failing one, you will see no difference, which is why this problem is easy to miss.

## Common mistakes

| Mistake | What happens |
|---|---|
| `matrix` outside `strategy` | The workflow file is refused |
| `$matrix.suite` instead of `${{ matrix.suite }}` | The terminal looks for its own variable and finds nothing |
| Unquoted `3.10` in a list | It becomes `3.1` |
| Copying jobs instead of using a matrix | The copies slowly become different |
| A new test file that is not in the list | It never runs in CI |

## In real projects

- Cache the libraries, so that each cell does not download them again. On GitHub, `actions/setup-python` has a `cache: pip` option.
- Guard against forgotten files. A tiny test can compare the files in `tests/` with the matrix. [`tests/test_ci_cd.py`](../../tests/test_ci_cd.py) in this repository checks part of that.
- Use `max-parallel` when cells share something limited, such as one test database or a few GPUs.
- Measure before you split. If the whole job takes 40 seconds, a matrix brings clearer names but probably no speed.

## Check your understanding

<details>
<summary>1. A matrix has two lists, one with 4 values and one with 3. How many jobs run?</summary>

12, one for every combination.
</details>

<details>
<summary>2. You split a job into three cells, but the total time did not change. Name two possible reasons.</summary>

Installing the libraries may take most of the time, and every cell repeats it. Or there is only one free runner, so the cells wait for each other.
</details>

<details>
<summary>3. Why is <code>fail-fast: false</code> a better choice here?</summary>

The three suites test different things. A failure in one says nothing about the others, so you want to see all results after one push.
</details>

## Exercises

1. Add a second list with two Python versions, and use `actions/setup-python` with `python-version: ${{ matrix.python }}`. Count the checks on the pull request.
2. Write a shell command that lists test files which are missing from the matrix.

## Summary

A matrix turns one job definition into several parallel jobs, one per value. It gives clear, separate results and avoids copied code. Turn off `fail-fast` when the cells test different things, and remember that each cell pays the setup cost again.

**Next:** [Day 79](../day-79-upload-artifacts/) saves the files that a job produces before its machine disappears.
