# Day 82: Compose Gitea Workflows via workflow_call

**Time:** 40 minutes · **Tools:** GitHub Actions or Gitea Actions

## What you will learn

- Why copied workflow steps cause trouble
- How one workflow file can call another, like a function
- What is passed to the called file, and what is not
- How to replace working code without changing what it does

## The problem

The fraud-detector project has a workflow file, `main.yml`, with three long jobs: `lint`, `test` and `report`. The release workflow needs the same tests, and next month a nightly workflow will need them too.

So people copy. Now imagine that the tests need one more library. You must find and change every copy. If you forget the one in the release workflow, the pull requests are green, and the release fails on the day it matters.

A colleague has begun to repair this. They moved each job into a file of its own: `lint.yml`, `test.yml` and `report.yml`. But in `main.yml`, only `lint` uses the new file. `test` and `report` still contain their old, copied steps.

You will finish the work. You are done when `main.yml` contains no steps at all, only three calls, and the pull request still runs the same three checks and is green.

## Theory

### Do not repeat yourself

You already know the answer from Python. When the same ten lines appear in three places, you write a function and call it three times. A **reusable workflow** is a function for CI:

| Python | Workflow |
|---|---|
| `def test():` | A file with `on: workflow_call` |
| `test()` | `uses: ./.github/workflows/test.yml` |
| Arguments | `with:` |
| Return values | `outputs:` |

The file that is called is the **callee**. The file that calls it is the **caller**.

```mermaid
flowchart TD
  M["main.yml: pull requests"] --> L["lint.yml"]
  M --> T["test.yml"]
  M --> R["report.yml"]
  V["release.yml: version tags"] --> T
```

With this structure, there is **one** definition of "our tests". Everyone who calls it gets every improvement.

### workflow_call is an event

You have met events such as `pull_request` and `push`. `workflow_call` means: "Start me when another workflow asks." A file that has only this event never runs alone. If you push a change to `test.yml`, and no caller runs, then nothing happens.

### A job that calls has no steps

There are two kinds of jobs:

- a **normal** job has `runs-on` and `steps`
- a **calling** job has `uses`, and the callee brings its own machines and steps

One job cannot be both. The caller does not have a machine on which it could run steps.

Do not confuse the two places where `uses` can appear:

| Where | What it runs |
|---|---|
| Inside a **step** | One ready-made action, such as `actions/checkout` |
| Directly in a **job** | A whole workflow file with its own jobs |

### What crosses the border

A Python function does not see the local variables of its caller. It is similar here:

- `env` values from the caller's file do **not** reach the callee.
- Secrets do not reach it by themselves either. The caller passes them by name, or all of them with `secrets: inherit`.
- Settings are passed with `with`, and the callee must declare them as `inputs`.
- Files are not shared, because each job has its own machine. Use an artefact, as on [Day 79](../day-79-upload-artifacts/).

These rules look strict, but they are useful. You can read the callee alone and know everything it depends on.

### Refactoring

Changing the structure of code without changing what it does is called **refactoring**. The rule is: same behaviour before and after. So the best proof is a comparison. The same checks must run, with the same commands and the same results.

## Step by step

The lab's files are in [`solution/`](solution/) and use the folder `.gitea/workflows/`. On GitHub, use `.github/workflows/` in both the location **and** the `uses` lines.

### 1. Write the callee for the tests

In the project from Day 76:

```bash
git switch main && git pull
git switch -c add-reusable-workflows
```

Create `.github/workflows/test.yml`:

```yaml
name: Test

on:
  workflow_call:

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Install test dependencies
        run: pip install --break-system-packages pytest pandas numpy scikit-learn joblib
      - name: Run pytest
        run: python3 -m pytest tests -v
```

Only one thing is new: the event. `workflow_call:` has nothing after the colon, because we do not need any settings yet. The colon must stay.

This lab runs all tests in one job. You could keep the matrix from [Day 78](../day-78-test-matrix/), which also works inside a callee.

### 2. Write the other two

Create `lint.yml` and `report.yml` in the same way. Move the jobs that you wrote on Days 76 and 79 into them, and use `on: workflow_call:` in both. Compare with [`lint.yml`](solution/lint.yml) and [`report.yml`](solution/report.yml). On GitHub, keep `upload-artifact@v4`.

### 3. Write the caller

Rename `ci.yml` to `main.yml`, and replace its content:

```bash
git mv .github/workflows/ci.yml .github/workflows/main.yml
```

```yaml
name: Main

on:
  pull_request:
    branches: [main]
  push:
    branches: [main]

jobs:
  lint:
    uses: ./.github/workflows/lint.yml
  test:
    uses: ./.github/workflows/test.yml
  report:
    uses: ./.github/workflows/report.yml
```

`./` means "in this same repository, at this same commit". So a pull request that changes `test.yml` is tested with its own new version.

If you still have the `register` job from Day 80, give it a file of its own as well, and call it with `secrets: inherit`.

### 4. Check before you push

[`actionlint`](https://github.com/rhysd/actionlint) reads workflow files and finds mistakes without running them. Install it, then run it in the project folder:

```bash
actionlint
```

No output means that it found nothing. This is what it says when a job has both `uses` and `steps`:

```text
main.yml:6:5: when a reusable workflow is called with "uses", "steps" is not
available. only following keys are allowed: "name", "uses", "with", "secrets",
"needs", "if", and "permissions" in job "lint" [syntax-check]
```

### 5. Push and compare

```bash
git add .
git commit -m "Move jobs to reusable workflows"
git push -u origin add-reusable-workflows
```

Open the pull request. All three jobs must run. On GitHub, a called job shows both names, such as `test / test`: first the caller's job, then the callee's job.

Open the log of the tests and check that the same number of tests ran as before. My notes from this lab end before the final run, so I have no output to show here.

## Going further: a setting for the callee

Suppose that one caller needs Python 3.12 and another needs 3.13. Add an input:

```yaml
on:
  workflow_call:
    inputs:
      python-version:
        type: string
        default: "3.12"

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ inputs.python-version }}
```

The caller may now choose a value, or accept the default:

```yaml
  test:
    uses: ./.github/workflows/test.yml
    with:
      python-version: "3.13"
```

## Common mistakes

| Mistake | What happens |
|---|---|
| Leaving `runs-on` or `steps` next to `uses` | The workflow is refused |
| `uses: test.yml` without the full path | The file is not found. Start with `./` |
| Leaving `push` in the callee as well | It runs twice: alone, and when called |
| Expecting the caller's secrets or `env` to be there | Empty values in the callee |
| Renaming a job or workflow and forgetting the branch rules | The required check never arrives. See [Day 84](../day-84-branch-protection/) |

## In real projects

- **Share between repositories.** A caller can use a file from another repository: `uses: my-org/workflows/.github/workflows/test.yml@v1`. Refer to a tag or a commit. If you use `@main`, one bad change there breaks every project at once.
- **Do not split too early.** Two copies are often easier to read than one file with many settings. Split when you keep changing the same thing in several places.
- **Choose the right tool.** To share a few **steps** inside a job, use a *composite action*. To share whole **jobs**, use a reusable workflow.

## Check your understanding

<details>
<summary>1. You push a change to <code>lint.yml</code> on a branch without a pull request. What runs?</summary>

Nothing. `lint.yml` starts only when it is called, and `main.yml` starts for pull requests and for pushes to `main`.
</details>

<details>
<summary>2. The callee needs a token. The caller's repository has it as a secret, but the callee gets an empty value. Why?</summary>

Secrets are not passed on by themselves. Add `secrets: inherit` to the calling job, or pass the secret by name.
</details>

<details>
<summary>3. How do you prove that this refactoring changed nothing important?</summary>

Compare the runs before and after: the same jobs, the same commands, the same number of tests, and the same artefact.
</details>

## Exercises

1. Call `test.yml` from the release workflow of Day 81. Use `needs: test` in the publishing job, so that nothing is published when a test fails.
2. Add an input `suite` to `test.yml`, and call it once for each test file.
3. Put `steps:` next to a `uses:` and run `actionlint`. Then remove it.

## Summary

A reusable workflow is a function for CI: write a job once, start it with `workflow_call`, and call it with `uses`. The callee sees only what you pass to it. Refactoring like this should change the structure and nothing else, so compare the runs before and after.

**Next:** [Day 83](../day-83-revert-a-merge/) repairs `main` after a bad change was merged.
