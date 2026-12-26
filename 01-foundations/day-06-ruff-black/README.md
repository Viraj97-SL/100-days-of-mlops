# Day 6: Fix a Broken Ruff and Black Configuration

**Time:** 35 minutes · **Tools:** Ruff, Black

## What you will learn

- The difference between a formatter and a linter
- What `pyproject.toml` is for
- How to choose which rules a linter checks
- Why some fixes are safe for a tool, and others need a person

## The problem

You ask a colleague to review your code. You get eleven comments back: a missing space, imports in the wrong order, a line that is too long. Nobody noticed that one variable is never used, which was the only comment that mattered.

The team decides that tools should do this work. Every change must pass two commands before anyone reviews it:

```bash
ruff check src/
black --check src/
```

At the moment, both fail. The settings are incomplete, and the code is messy. You are done when:

- both tools allow lines of up to **120** characters
- Ruff checks the rule groups `E`, `F`, `W` and `I`, set in the section `[tool.ruff.lint]`
- both commands finish without a complaint

## Theory

### Formatter and linter

Think of a book before it is printed.

- The **typesetter** makes every page look the same: margins, spacing, line breaks. The meaning does not change.
- The **proofreader** reads the text and marks problems: a word used wrongly, a name that appears once and never again.

| | Formatter | Linter |
|---|---|---|
| Like the | Typesetter | Proofreader |
| Tool here | Black | Ruff |
| Question | "Does it look right?" | "Is something wrong?" |
| What it does | Rewrites the layout | Reports problems, and can fix some |

Neither tool runs your code. They only read it. So they can find a misspelled variable name, but they cannot tell you that the answer is wrong.

### Why one fixed style?

Black has very few settings, on purpose. You may not like every choice it makes, but the discussion is over. Everyone's code looks the same, and a review shows only real changes, not moved spaces.

### Rules have codes

Ruff can check many hundreds of rules. Each has a code: letters for the family, and a number.

| Family | What it catches | Example |
|---|---|---|
| `E` | Style errors | `E701`: two statements on one line |
| `W` | Style warnings | `W291`: a space at the end of a line |
| `F` | Likely bugs | `F401`: an unused import. `F821`: a name that does not exist |
| `I` | Import order | `I001`: imports are not sorted |

`F` is the most valuable. `F821` finds a misspelled name in a second. Without it, you might find out after three hours of training, when the program reaches that line.

You decide which families to check with `select`. A family you do not select is silent.

### Where the settings live

`pyproject.toml` is one file for the settings of many Python tools. It is written in **TOML**, a simple format in which square brackets start a section:

```toml
[tool.black]
line-length = 120
```

This means: "for the tool Black, `line-length` is 120". Because the file is in Git, everyone on the team uses the same settings.

### Safe and unsafe fixes

Ruff can repair some problems with `--fix`. It sorts its repairs into two groups:

- **Safe**: the program should behave the same afterwards, as when a trailing space is removed.
- **Unsafe**: the behaviour or the meaning might change. Ruff tells you about these, but does not apply them unless you add `--unsafe-fixes`.

You will meet one of each below.

## Step by step

### 1. Get the broken version

The files in `start/` are my own practice version. My notes do not record the lab's original settings.

```bash
cp -r start ~/ruff-practice && cd ~/ruff-practice
python3 -m venv env && source env/bin/activate
pip install ruff black
```

I used Ruff 0.17.8 and Black 26.12.0. Other versions may show slightly different messages.

### 2. Run both checks

```bash
ruff check src/ --output-format concise
```

`check` is the linter. `--output-format concise` prints one line per problem.

```text
warning: The top-level linter settings are deprecated in favour of their counterparts in the `lint` section. Please update the following options in `pyproject.toml`:
  - 'select' -> 'lint.select'
src/features.py:1:8: F401 [*] `sys` imported but unused
src/features.py:5:27: E701 Multiple statements on one line (colon)
src/features.py:7:5: F841 Local variable `threshold` is assigned to but never used
Found 3 errors.
[*] 1 fixable with `--fix` (1 unsafe fix available with `--fix --unsafe-fixes`).
```

How to read `src/features.py:1:8: F401 [*]`: the file, line 1, column 8, the rule, and `[*]` for "I can fix this safely".

```bash
black --check src/
```

`--check` means "only tell me, do not change anything". Black answers `1 file would be reformatted.`

### 3. Repair the settings first

The practice file looks like this:

```toml
[tool.black]
line-length = 88

[tool.ruff]
line-length = 120
select = ["E", "F"]
```

There are three problems:

1. Black's limit is 88, not 120.
2. `select` is in the old place. Linter settings moved to `[tool.ruff.lint]`. **Deprecated** means "still works, but will be removed one day".
3. The families `W` and `I` are missing.

The corrected file:

```toml
[tool.black]
line-length = 120

[tool.ruff]
line-length = 120

[tool.ruff.lint]
select = ["E", "F", "W", "I"]
```

It is also in [`solution/pyproject.toml`](solution/pyproject.toml). Line length stays in `[tool.ruff]`, because it is a general setting and not only for the linter.

### 4. Check again: now there are more errors

```text
src/features.py:1:1: I001 [*] Import block is un-sorted or un-formatted
...
Found 4 errors.
```

You improved the settings, and the number went up from three to four. That is progress. The unsorted imports were always there. Before, nobody was looking.

### 5. Let the tools fix what they can

```bash
ruff check src/ --fix
black src/
```

Ruff removes the unused import and sorts the others. Black repairs the layout, which also solves `E701`, because it puts the two statements on separate lines. Run Ruff first: its edits can leave the layout untidy, and Black then has the last word.

### 6. The error that stays

```bash
ruff check src/
```

```text
F841 Local variable `threshold` is assigned to but never used
  --> src/features.py:11:5
   |
10 | def is_night(hour):
11 |     threshold = 22
   |     ^^^^^^^^^
12 |     return hour >= 22 or hour <= 5
   |
help: Remove assignment to unused variable `threshold`
...
note: This is an unsafe fix and may change runtime behavior
```

Both tools ran, and one problem is left. Ruff does not know what the author wanted. There are two possible stories:

- The variable is a leftover, and should be **deleted**.
- The variable was meant to be **used**, and somebody typed `22` a second time.

Here the second story makes sense. If someone later changes `threshold` to 23, they will expect the function to change too, and it will not. So use it:

```python
def is_night(hour):
    threshold = 22
    return hour >= threshold or hour <= 5
```

With `--unsafe-fixes`, Ruff would have deleted the line. The check would be green, but the author's intention would be gone.

### 7. Prove it

```bash
ruff check src/ && black --check src/
echo $?
```

`$?` holds the **exit code** of the last command: `0` means success, anything else means failure. CI systems look at this number, not at the text.

## Break it on purpose

What if the two limits differ? Set Black to 120 and Ruff to 88, then save a 91-character line in a file. I tried it:

```text
a.py:2:89: E501 Line too long (91 > 88)
```

Black says the file is fine, and Ruff says it is not. Running Black again never helps. This is why both limits must be the same.

## Common mistakes

| Mistake | Result |
|---|---|
| Running `black src/` in CI without `--check` | Black changes the files on the server and reports success |
| Adding `--unsafe-fixes` to make errors go away | Code is changed without anyone thinking about it |
| Believing "all checks passed" means "correct" | The tools read the code, but never run it |
| Fixing style and logic in one commit | The real change is hidden among hundreds of moved spaces |

## In real projects

- **Consider one tool instead of two.** `ruff format` is a formatter with a style very close to Black's. One tool is less to install and configure.
- **Pin the versions.** A new release can add or change rules, and your checks can fail although your code did not change.
- **Review what `--fix` changed.** Sometimes an import looks unused, but importing it has an effect, such as registering a plugin. Mark that line with `# noqa: F401` to tell Ruff to leave it.
- **Add rules slowly.** Turning on everything in an old project gives thousands of messages, and people stop reading them.

The repo's [tests](../../tests/test_foundations.py) apply this configuration to a messy file and check that both commands pass.

## Check your understanding

<details>
<summary>1. Your code contains <code>retrun_value</code>, a misspelled variable name that does not exist. Which tool finds it?</summary>

Ruff, with rule `F821` (undefined name). Black does not look at meaning, so it would format the misspelled name beautifully.
</details>

<details>
<summary>2. You add a rule family, and 40 new errors appear. Did you break the code?</summary>

No. The problems existed before. You can see them now.
</details>

<details>
<summary>3. Why does Ruff not remove <code>threshold = 22</code> with a normal <code>--fix</code>?</summary>

Because it cannot know whether the variable is a leftover or a forgotten part of the logic. A person must decide.
</details>

## Exercises

1. Remove `"I"` from `select` and mix up the imports. Does `ruff check` notice?
2. Run `ruff rule F841` and read the explanation. Then look up one rule that you have never heard of.
3. Run the two tools on an old project of yours. Which finding was a real bug?

## Summary

Black makes code look the same, and Ruff finds likely mistakes. Keep their settings together in `pyproject.toml`, with the same line limit. Let the tools repair what is safe, and think for yourself about the rest.

**Next:** [Day 7](../day-07-python-package/) turns the code into something others can install.
