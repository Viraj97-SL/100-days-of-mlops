# Day 8: Fix a Broken pre-commit Configuration

**Time:** 40 minutes · **Tools:** pre-commit, Ruff, Black, Git

## What you will learn

- What a Git hook is
- What the pre-commit tool adds to Git's own hooks
- How to read and write `.pre-commit-config.yaml`
- Why running the checks a second time often passes, and when it does not

## The problem

On [Day 6](../day-06-ruff-black/) your team agreed to run Ruff and Black. A week later, half the changes still arrive unformatted. Nobody refuses; people forget. They save their work at six in the evening, and the server rejects it ten minutes later when they have gone home.

The team wants the checks to run by themselves, at the moment someone makes a commit. A teammate has written a draft configuration, but the tool refuses to use it. You are done when these five checks run on every commit:

| Check | What it does |
|---|---|
| `trailing-whitespace` | Removes spaces at the end of lines |
| `end-of-file-fixer` | Makes sure a file ends with one line break |
| `check-yaml` | Reports YAML files that cannot be read |
| `ruff` | Finds likely mistakes in Python code |
| `black` | Formats Python code |

Each one must come from its official repository, with a fixed version.

## Theory

### What a Git hook is

When you run `git commit`, Git does several things in order. At some points it looks in the folder `.git/hooks` for a program with a special name. If it finds one, it runs it. That program is a **hook**.

The hook named `pre-commit` runs **before** the commit is created. If it ends with an error, Git cancels the commit.

```mermaid
flowchart LR
  C["git commit"] --> H["pre-commit hook"]
  H -->|"all checks pass"| S["Commit is saved"]
  H -->|"a check fails"| X["Commit is cancelled"]
```

Think of the door of a car that beeps when you leave the lights on. You find out while you can still fix it with one hand, not the next morning.

### Why a separate tool?

You could write the hook yourself, but there is a problem. The folder `.git/` is **not** part of what you share. When a colleague clones the project, they do not get your hooks. You would also have to install Ruff and Black on every computer, in the same version.

The tool called **pre-commit** (with the same name as the hook, which is confusing) solves both:

- The list of checks is in `.pre-commit-config.yaml`, a normal file in the project that everyone gets.
- The tool downloads each check, installs it in its own separate environment and remembers it. You do not need Ruff on your computer.

Each person still has to run `pre-commit install` once. That command writes the small program into `.git/hooks`.

### How to read the configuration

```yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.6.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
```

| Key | Meaning |
|---|---|
| `repo` | The Git repository that contains the checks |
| `rev` | Which version of it to use. Short for *revision* |
| `hooks` | Which checks from that repository to run |
| `id` | The name of one check. The repository decides the names |

### Why `rev` is required

`rev` normally holds a **tag**, a name for one fixed point in the repository's history. With it, everyone runs the same version, today and next month. Without it, a check could pass for you and fail for a colleague, because they downloaded it a week later. It is the same idea as the lockfile on [Day 3](../day-03-uv-lockfile/).

A version that is written down also gets old. `pre-commit autoupdate` moves every `rev` to the newest release. You decide when that happens.

### Two kinds of checks

- **Fixers** change your file. `trailing-whitespace`, `end-of-file-fixer` and `black` work like this. When they change something, they report **Failed**, because the file is no longer the one you wanted to commit.
- **Reporters** only tell you. `check-yaml` works like this, and so does `ruff` unless you ask it to fix things.

So "Failed" has two meanings: "I repaired it, look and try again" or "you must repair it".

## Step by step

### 1. Get the broken version

The files in `start/` are my own practice version. Its Ruff address is the one from my failed attempt in the lab; the other mistakes are mine.

```bash
cp -r start ~/hook-practice && cd ~/hook-practice
python3 -m venv ~/hook-env && source ~/hook-env/bin/activate
pip install pre-commit
git init
git add .
```

pre-commit works only in a Git repository, and it looks only at files that Git knows. That is why you need `git init` and `git add`.

### 2. Read the first error

```bash
pre-commit run --all-files
```

`run` starts the checks without a commit. `--all-files` checks every file that Git tracks, not only the ones you changed.

```text
An error has occurred: InvalidConfigError:
==> File .pre-commit-config.yaml
==> At Config()
==> At key: repos
==> At Repository(repo='https://github.com/pre-commit/pre-commit-hooks')
=====> Missing required key: rev
```

Read it like directions to a house: this file, the key `repos`, this repository, and there the key `rev` is missing.

### 3. Compare the draft with the goal

The tool found one mistake. It cannot find the others, because it does not know what your team wants:

- `check-yaml` is not in the list
- Black is missing completely
- the Ruff address uses `charliermarsh`, a person's account. Ruff now belongs to the organisation `astral-sh`

The corrected file:

```yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.6.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml

  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.4.4
    hooks:
      - id: ruff

  - repo: https://github.com/psf/black-pre-commit-mirror
    rev: 24.4.2
    hooks:
      - id: black
```

Notice that Black's tag has no `v`. The tag must be written exactly as the repository writes it.

It is also in [`solution/.pre-commit-config.yaml`](solution/.pre-commit-config.yaml).

### 4. Run it on a messy file

`process.py` has an unused import, spaces at the end of a line, odd spacing and no final line break.

```bash
git add .
pre-commit run --all-files
```

The first run takes longer, because the tool downloads and installs everything. The result, shortened:

```text
trim trailing whitespace.................................................Failed
- files were modified by this hook
fix end of files.........................................................Failed
- files were modified by this hook
check yaml...............................................................Passed
ruff.....................................................................Failed
process.py:1:8: F401 [*] `os` imported but unused
black....................................................................Failed
- files were modified by this hook
```

Four failures. Look for the line `files were modified by this hook`. Three have it. Ruff does not.

### 5. Run it again

```bash
git add .
pre-commit run --all-files
```

```text
trim trailing whitespace.................................................Passed
fix end of files.........................................................Passed
check yaml...............................................................Passed
ruff.....................................................................Failed
process.py:1:8: F401 [*] `os` imported but unused
black....................................................................Passed
```

You may read the advice "if it fails, run it again". It works for fixers. Ruff only reported the problem, so nothing has changed, and it will fail a hundred times.

Delete the line `import os` yourself, then run the two commands once more. Now everything passes.

### 6. Connect it to Git

```bash
pre-commit install
```

```text
pre-commit installed at .git/hooks/pre-commit
```

Up to now, you started the checks by hand. From now on, Git does it. Try it: put `import os` back, then run:

```bash
git add .
git commit -m "test"
git log
```

The checks run and Ruff fails. `git log` answers that there are no commits yet, so the commit was really cancelled. Remove the import, repeat the commands, and the commit is saved. (If Git asks who you are, set your name and email with `git config` first.)

### 7. Update the versions

```bash
pre-commit autoupdate
```

```text
[https://github.com/pre-commit/pre-commit-hooks] updating v4.6.0 -> v6.0.0
[https://github.com/astral-sh/ruff-pre-commit] updating v0.4.4 -> v0.17.8
[https://github.com/psf/black-pre-commit-mirror] updating 24.4.2 -> 26.12.0
```

Your numbers will be newer. In the version of Ruff that I got, the check appears as `ruff (legacy alias)`. It still works, and its new name is `ruff-check`.

## What went wrong for me

My first attempt in the lab failed the check:

> The ruff-pre-commit URL must reference the astral-sh organisation - found 'https://github.com/charliermarsh/ruff-pre-commit'

Ruff began in the personal account of its author, Charlie Marsh, and later moved to the company Astral.

Afterwards I tried the old address again, and it **still worked**: GitHub sends you on to the new place. So the tool gives no warning at all. That does not make it safe. Your project then depends on a redirect that you do not control. Use the official address, and look it up in the tool's documentation, not in an old blog post.

## Common mistakes

| Mistake | Result |
|---|---|
| Writing the file but never running `pre-commit install` | Nothing happens at commit time |
| Forgetting `git add` after a fixer changed the file | The repaired version is not in the commit, so the check fails again |
| Running with `--all-files` before `git add` on a new file | The new file is not checked, because Git does not know it yet |
| Installing a newer Ruff with pip but not changing `rev` | You and the hook use different versions and may get different results |

## In real projects

- **Run the same checks in CI.** Anyone can skip the hook with `git commit --no-verify`, or forget to install it. The hook is a help for people. The CI check is the rule. See [Day 76](../../09-ci-cd/day-76-lint-and-test/).
- **Let Ruff repair the safe things.** Add `args: [--fix]` under `- id: ruff`. Put Ruff before Black, so that Black formats what Ruff leaves.
- **Keep hooks fast.** If each commit takes a minute, people will skip them. Leave slow tests to CI.
- **Update versions in a separate pull request.** A new Black version can reformat many files, and that should not be mixed with real work.

## Check your understanding

<details>
<summary>1. A new colleague clones the project. Do the checks run on their first commit?</summary>

Not until they run `pre-commit install`. The configuration comes with the clone, but `.git/hooks` does not.
</details>

<details>
<summary>2. Black says "Failed" and "files were modified by this hook". What do you do?</summary>

Look at the change, run `git add` on the file and commit again. Black has already repaired it.
</details>

<details>
<summary>3. Why is a hook alone not enough to protect the main branch?</summary>

It runs on each person's computer, where it can be missing or skipped. A check on the server applies to everyone.
</details>

## Exercises

1. Add `args: [--fix]` to the Ruff check, put the unused import back and run the checks twice. What does the first run say now?
2. Create a file `bad.yaml` with the content `a: b: c`, add it to Git and run `pre-commit run check-yaml --all-files`. Read the error and correct the file.
3. Make a commit with `--no-verify`. Then find a way to discover the problem afterwards.

## Summary

A Git hook runs your checks at the best moment: before a mistake is saved. pre-commit keeps the list of checks in the project, with fixed versions. Fixers often pass on the second run, but a reporter waits for you.

**Next:** [Day 9](../day-09-cookiecutter/) puts everything from this module into a template.
