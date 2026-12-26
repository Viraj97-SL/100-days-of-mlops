# Day 5: Fix a Broken ML Workflow Makefile

**Time:** 40 minutes · **Tools:** GNU Make

## What you will learn

- What Make is, and why ML teams use it
- How to read and write a Makefile: targets, prerequisites and recipes
- Why a tab and four spaces are not the same thing
- What `.PHONY` protects you from
- Why the order of steps in the file does not matter

## The problem

To run your fraud-detection project, a new colleague has to type five commands:

```bash
python3 -m venv mlops-venv
mlops-venv/bin/pip install -r requirements.txt
python src/data/process_data.py
python src/models/train.py
pytest tests/
```

They must run in this order. If someone forgets the data script, the model trains on old data. Nobody wants to remember this, so a teammate wrote a **Makefile**, a file that gives these commands short names. The plan is that everyone types `make all`.

But `make all` stops with an error, and the file has more than one mistake. You are done when:

- six names work: `setup`, `data`, `train`, `test`, `clean` and `all`
- `make all` runs `setup`, `data`, `train` and `test`, in that order, without an error
- none of the names can be confused with a real file or folder

## Theory

### What Make is

Make is a program that reads a file called `Makefile` and runs the commands in it. It was created in the 1970s to compile C programs. ML teams use it because it is small, easy to install on any Linux system, and because `make train` is easier to remember than a long command.

A Makefile is also a kind of documentation. A README may describe an old command. The Makefile contains the command that people really run.

### The three parts of a rule

A Makefile is a list of **rules**. Each rule looks like this:

```makefile
target: prerequisite1 prerequisite2
	command
```

| Part | Meaning | In a kitchen |
|---|---|---|
| **Target** | The thing you want | Soup |
| **Prerequisites** | What must be done first | Chopped vegetables, stock |
| **Recipe** | The commands that produce it | "Boil for 20 minutes" |

When you type `make soup`, Make first looks at the prerequisites and takes care of each one. Then it runs the recipe.

A rule may have no recipe at all. Our `all` is like that. It does nothing itself; it only lists what must happen first:

```mermaid
flowchart LR
  all --> setup
  all --> data
  all --> train
  all --> test
```

If you type `make` with no name, Make runs the **first** target in the file.

### The file is not a script

A Python script runs from top to bottom. A Makefile does not. Make starts from the target you asked for and follows its prerequisites. You could move the `train` rule to the top of the file, and `make all` would do exactly the same.

This also means that a rule nobody asks for never runs, even if it is in the perfect place.

### Tabs, not spaces

Recipe lines must start with a **tab character**. The tab is how Make knows "this is a command". Many editors insert spaces when you press the Tab key, because Python prefers spaces. On the screen you cannot see the difference. Make can.

### Each line gets its own shell

A **shell** is the program that runs your commands. Make starts a new one for every line of a recipe, so what one line changes is lost for the next:

```makefile
bad:
	cd src
	pwd

good:
	cd src && pwd
```

`make bad` prints the project folder, not `src`. The first shell moved into `src` and then ended. `&&` keeps both commands in one shell.

This is also why `source mlops-venv/bin/activate` on its own line has no effect on the next line.

If a command fails, Make stops there. That is good: you do not want to train a model after the data step failed.

### Targets are files, unless you say otherwise

This part surprises most people. Make was built to create **files**. So it assumes that every target is the name of a file. Before it runs a recipe, it asks: does this file exist, and is it newer than its prerequisites? If so, there is nothing to do.

For compiling programs, this saves a lot of time. For us, it is a trap: our project has a target called `data` **and** a folder called `data`.

`.PHONY` solves this. It tells Make: "these names are not files, always run them".

```makefile
.PHONY: setup data train test clean all
```

## Step by step

### 1. Get the broken version

The files in `start/` are my own practice version, not the lab's original project.

```bash
cp -r start ~/make-practice && cd ~/make-practice
python3 -m venv ~/make-env && source ~/make-env/bin/activate
pip install pytest
make all
```

The environment in the second line gives you a `python` and a `pytest` command. If `make` itself is missing, install it with `sudo apt install make`.

You should see:

```text
Makefile:4: *** missing separator.  Stop.
```

`Makefile:4` means line 4 of the file. "Missing separator" is a poor way of saying "I expected a tab here".

### 2. Make the invisible visible

```bash
cat -A Makefile
```

`-A` shows hidden characters. `$` marks the end of a line, and a tab appears as `^I`:

```text
setup:$
    python3 -m venv mlops-venv$
```

There is no `^I`, so these are spaces. Replace the four spaces at the start of each line with a tab. You can do it in your editor, or with this command on Linux:

```bash
sed -i 's/^    /\t/' Makefile
```

`sed` edits text, `-i` changes the file itself, `^` means "start of the line" and `\t` is a tab.

### 3. Run it again and meet the second mistake

```bash
make all
```

The setup now works, but training crashes. I have shortened the output:

```text
python src/models/train.py
Traceback (most recent call last):
...
FileNotFoundError: [Errno 2] No such file or directory: 'data/processed/clean.csv'
make: *** [Makefile:11: train] Error 1
```

`train.py` needs a file that the `data` step creates. That step is in the Makefile, so why did it not run? Look at the last line:

```makefile
all: setup train test
```

`data` is not on the list. Add it:

```makefile
all: setup data train test
```

Run `make all` once more. This time you see every step (shortened):

```text
python src/data/process_data.py
processed 2 rows
python src/models/train.py
model saved
pytest tests/
...
============================== 1 passed in 0.03s ===============================
```

### 4. Find the third mistake, the silent one

Everything works, so it looks finished. Now run the data step again:

```bash
make data
```

```text
make: 'data' is up to date.
```

Your script did **not** run. The first run created a folder called `data`, so Make now believes that the target exists. If you add new transactions and run `make all`, the model trains on the old ones, with no error message.

Add this line at the top of the file:

```makefile
.PHONY: setup data train test clean all
```

`make data` now prints `processed 2 rows` every time.

### 5. Understand the clean rule

```makefile
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf .pytest_cache
	rm -rf models/*
```

- `find . -type d -name "__pycache__"` looks for folders with that name. Python stores compiled code in them.
- `-exec rm -rf {} +` deletes every folder found. `{}` stands for the names.
- `models/*` means everything **inside** `models`, so the folder itself stays. The `*` does not match hidden files, so `.gitkeep` survives.

The complete file is [`solution/Makefile`](solution/Makefile).

### 6. Check without running

```bash
make -n all
```

`-n` prints the commands but does not run them. Use it whenever a Makefile is new to you, especially before `make clean`.

## What went wrong for me

In the lab I had both visible mistakes. First came `Makefile:9: *** missing separator. Stop.`, because my lines started with spaces.

Then the checker told me that `all` depended on `setup`, `train` and `test`, but not on `data`. I could not see the problem, because everything was in the right order in my file. That was the lesson: Make does not care about the order in the file. It cares about the list after `all:`.

## A weakness in the solution

The `setup` step creates `mlops-venv`, but the later steps do not use it. They run whichever `python` and `pytest` your terminal finds first. On a computer where pytest is installed only inside `mlops-venv`, you get:

```text
pytest tests/
make: pytest: No such file or directory
```

Worse, on another computer it may find an old pytest and say nothing. The fix is to give the full path, `mlops-venv/bin/python`. Exercise 1 does this.

## Common mistakes

| Mistake | Result |
|---|---|
| Spaces before a command | `missing separator` |
| Forgetting `.PHONY` | The step is skipped when a file or folder has the same name |
| `cd folder` on its own line | The next line runs in the original folder |
| Writing `$VAR` for a shell variable | Make reads `$V` itself. Write `$$VAR` |

## In real projects

- **Declare the real dependencies.** Prerequisites are handled from left to right only while Make does one thing at a time. With `make -j2`, it runs two at once. I tested a rule `all: a b`, where `a` was slow, and `b` finished first. Write `train: data`, so Make knows that one needs the other.
- **Use the same commands in CI.** CI is a server that checks every change. If it runs `make test` too, a check that passes for you is more likely to pass there.
- **Know the limit.** For real files, Make compares times, not contents. [DVC pipelines](../../02-dvc/day-14-dvc-pipeline/) compare contents, which suits large data better.

## Check your understanding

<details>
<summary>1. A Makefile has a <code>test</code> target without <code>.PHONY</code>, and it works. One day someone creates a file called <code>test</code>. What happens?</summary>

`make test` says that `test` is up to date and runs nothing. The tests are skipped, although nobody changed the Makefile.
</details>

<details>
<summary>2. The rules are in the order <code>setup</code>, <code>data</code>, <code>train</code>, but the last line is <code>all: train data</code>. What runs first?</summary>

`train`. Make follows the prerequisite list, not the order of the rules.
</details>

<details>
<summary>3. Why does <code>source env/bin/activate</code> on its own recipe line not help the next line?</summary>

Each line runs in a new shell. The activation ends with the shell that ran it.
</details>

## Exercises

1. Add the line `PYTHON := mlops-venv/bin/python` near the top. Use `$(PYTHON)` in the `data` and `train` recipes, and `$(PYTHON) -m pytest tests/` in `test`. Check that it works after you run `deactivate`.
2. Give each step its real prerequisite, for example `train: data`. Delete the `data` folder and run `make -j4 all`. Does it still work? Compare with the original file.
3. Add a `help` target that prints one line about each command, and make it the default.

## Summary

A Makefile gives long commands short names and says what depends on what. Recipes need tabs, order comes from prerequisites, and `.PHONY` keeps names from being mistaken for files. The most dangerous mistake was the one with no error message.

**Next:** [Day 6](../day-06-ruff-black/) lets tools take care of code style.
