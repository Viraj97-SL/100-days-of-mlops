# Day 77: Fix a Failing Data-Quality Job in Gitea Actions

**Time:** 35 minutes · **Tools:** GitHub Actions or Gitea Actions, pytest, pandas

## What you will learn

- The difference between testing code, testing data and testing a model
- A calm method for finding out why a job is red
- What a "hollow gate" is, and why a green check can lie
- Why you must know which branch you are on before you fix anything

## The problem

The fraud-detector project now has two checks: `lint` and `test`. A colleague adds a third one, called `data-quality`. It should inspect the training data before anyone trains on it.

They open a pull request from the branch `add-data-validation`, and the result is:

```text
CI / lint           Successful
CI / test           Successful
CI / data-quality   Failing after 4s
```

The colleague is on holiday. The test file exists and passes when you run it by hand. So why does the job fail?

You are done when the job checks the **right file**, all three checks are green on that pull request, and it is merged.

## Theory

### Three kinds of tests in an ML project

Normal software can break because the code is wrong. A machine learning system can also break while the code is perfect, because the data changed or the model is bad.

| Kind | Question | Example |
|---|---|---|
| **Unit test** | Does a piece of code do what I expect? | Training twice gives the same model |
| **Data test** | Does the data look as the code assumes? | `hour` is always between 0 and 23 |
| **Model contract test** | Does the trained model keep its promises? | It accepts three inputs and answers 0 or 1 |

A **contract** is an agreement between two sides. The team that uses your model relies on it accepting certain inputs and returning certain outputs. You will meet all three kinds again on [Day 78](../day-78-test-matrix/).

### Why bad data is silent

Suppose a file contains an hour of `25`. The code does not crash. The model trains, the unit tests pass, and the predictions get a little worse. Nobody notices for weeks. A data test turns this silent problem into a loud one.

### Exit codes tell you what kind of failure you have

On [Day 76](../day-76-lint-and-test/) you learnt that any exit code except 0 means failure. pytest uses different numbers for different situations:

| Code | Meaning |
|---|---|
| 0 | All tests passed |
| 1 | At least one test failed |
| 4 | pytest was called wrongly, for example with a file that does not exist |
| 5 | No tests were found |

Code 1 says "your data or code has a problem". Codes 4 and 5 say "your **check** has a problem". That is a very different search.

### The hollow gate

A **gate** is a check that can stop a change. A **hollow gate** looks like one but cannot stop anything that matters.

In this lab, the job pointed to a file that did not exist, so it failed loudly. That was lucky. Imagine that it had pointed to another existing file, such as `tests/test_train.py`. Then `data-quality` would have been green forever, without looking at the data once.

A smoke alarm without a battery is worse than no alarm, because people trust it. So ask two questions about every check: *what does it look at?* and *have I seen it fail?*

## Step by step

### 1. Add the data tests

Continue in the project from Day 76. Start a branch from an up-to-date `main`:

```bash
git switch main && git pull
git switch -c add-data-validation
```

Create `tests/test_data_quality.py`:

```python
import pandas as pd

data = pd.read_csv("data/train.csv")


def test_expected_columns():
    assert list(data.columns) == ["amount", "hour", "num_tx_past_day", "is_fraud"]


def test_no_missing_values():
    assert data.notna().all().all()


def test_amount_is_positive():
    assert (data["amount"] > 0).all()


def test_hour_is_a_real_hour():
    assert data["hour"].between(0, 23).all()


def test_label_is_0_or_1():
    assert data["is_fraud"].isin([0, 1]).all()
```

In `data.notna().all().all()`, the first `.all()` checks each column and the second checks all columns together.

### 2. Add the broken job

Put this at the end of `.github/workflows/ci.yml`, lined up with `lint` and `test`. The mistake is included:

```yaml
  data-quality:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Install pytest and pandas
        run: pip install --break-system-packages pytest pandas
      - name: Run data-quality tests
        run: python3 -m pytest tests/test_data_validation.py -v
```

Also change the last line of the `test` job to `python3 -m pytest tests/test_train.py -v`. That job does not install pandas, so it must not collect the new file.

### 3. Read the failure

Push the branch, open a pull request, and select **Details** next to the red check. You can also get the same answer locally by copying the command from the failing step:

```bash
python3 -m pytest tests/test_data_validation.py -v
echo $?
```

```text
collecting ... collected 0 items
============================ no tests ran in 0.01s =============================
ERROR: file or directory not found: tests/test_data_validation.py
4
```

Three clues say the same thing: the message, "collected 0 items", and exit code 4. No test failed. **No test ran.**

### 4. Compare with reality

```bash
ls tests
grep -n "pytest tests" .github/workflows/ci.yml
```

The file is called `test_data_quality.py`. The workflow asks for `test_data_validation.py`. The fix is one line:

```diff
-        run: python3 -m pytest tests/test_data_validation.py -v
+        run: python3 -m pytest tests/test_data_quality.py -v
```

You could also rename the test file, and the job would turn green. But the file's name describes it well, and other people may refer to it. Change the thing that is wrong.

### 5. Confirm where you are, then push

```bash
git branch --show-current
git diff
git add .
git commit -m "Point data-quality job to the right file"
git push -u origin add-data-validation
```

The first command must print the branch that the pull request comes from. A pull request follows its branch: pushing a new commit updates it and starts the checks again. You do not need a new pull request.

### 6. The result

This was the final status in my lab:

```text
state: success [('CI / lint (pull_request)', 'success'),
 ('CI / test (pull_request)', 'success'),
 ('CI / data-quality (pull_request)', 'success')]
```

## What went wrong for me

I had the right fix very early. I still needed many attempts, because I applied it in the wrong place.

- **Wrong branch.** I was still following the steps of Day 76, so I worked on a branch called `add-ci`. The pull request came from `add-data-validation`. My fix was correct, but the pull request never saw it.
- **A reset that removed the evidence.** To "start clean", I reset my branch to `main`. The new test file existed only on `add-data-validation`, so it disappeared from my folder. Now the job failed even with the right name, and I nearly deleted the whole `data-quality` job to make the red mark go away. That would have been the hollowest gate of all.
- **A false suspect.** I pasted long, multi-line commands into the lab's browser terminal. The screen showed garbled text, and I believed that the workflow file was damaged. I rewrote it more than once. But the YAML check passed, and Git said `nothing to commit, working tree clean`. The file had not changed. When the screen and Git disagree, trust Git.

What ended it was one look at the situation, before changing anything:

```bash
git branch -a
ls tests
```

Together with a list of the open pull requests, this showed one open PR, from `add-data-validation`. Then the one-line fix worked the first time.

## Break it on purpose

Prove that the gate is not hollow. Add an impossible row and run both kinds of test:

```bash
echo "120.5,25,1,0" >> data/train.csv
python3 -m pytest tests/test_train.py -q
python3 -m pytest tests/test_data_quality.py -q
git restore data/train.csv
```

```text
2 passed in 1.15s
...
FAILED tests/test_data_quality.py::test_hour_is_a_real_hour - assert np.False_
1 failed, 4 passed in 0.33s
```

The unit tests are happy with an hour of 25. Only the data test catches it.

The lab's own test file would **not** have caught it. It checked five rows that were written inside the test itself, and never opened a data file. So even with the right file name, that gate told you nothing about real data.

## Common mistakes

| Mistake | Why it hurts |
|---|---|
| Changing things before reading the log | You fix problems that do not exist |
| Deleting the failing job | The red mark goes away, the problem stays |
| Fixing the wrong branch | The pull request never changes |
| Data tests that use made-up rows | They test the test, not the data |

## In real projects

- Test the real training data, or a fresh sample of it, right before training. A file in Git may be months old.
- Use a tool such as Great Expectations when the number of rules grows. See [Day 46](../../05-features-secrets-data-quality/day-46-data-quality-expectations/).
- Write messages into your assertions, such as `assert ok, "hour outside 0-23"`. The person who reads the log may not know the project.

## Check your understanding

<details>
<summary>1. A job fails with "collected 0 items" and exit code 5. Is your data bad?</summary>

You do not know. No test ran, so nothing was checked. Look at the path, the file names and the function names first.
</details>

<details>
<summary>2. You pushed a fix, but the pull request did not change. What do you check first?</summary>

Whether you pushed to the branch that the pull request comes from. Compare `git branch --show-current` with the branch name on the pull request page.
</details>

<details>
<summary>3. A check has been green for a year. Is that good?</summary>

Maybe. It could mean that nothing ever broke, or that the check cannot fail. Break something on a test branch to find out.
</details>

## Exercises

1. Add a data test that fails when less than 5% of the rows are fraud. Why could such a file be dangerous for training?
2. Point the job at `tests/test_train.py` and push. Everything is green. How could a reviewer notice the problem?

## Summary

Read the failing step before you change anything: "a test failed" and "no test ran" are different problems. A check is only worth something if it looks at the right thing and can really fail. And before every fix, make sure that you are on the branch the pull request uses.

**Next:** [Day 78](../day-78-test-matrix/) runs several test suites at the same time.
