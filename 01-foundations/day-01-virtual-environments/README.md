# Day 1: Create a Python Virtual Environment for ML

**Time:** 20 minutes · **Tools:** Python

> My own notes for this day are lost, so I wrote this lesson from scratch.

## What you will learn

- Why installing everything in one place goes wrong
- What a virtual environment really is (it is simpler than it sounds)
- How to create, use, check and delete one

## The problem

You have two projects on your laptop:

- **Project A** needs `pandas` version 1.5, because it was written two years ago.
- **Project B** needs `pandas` version 2.2, because it uses a new feature.

You install 2.2 for Project B. The next morning, Project A crashes. You changed nothing in it, yet you broke it.

This happens because, by default, Python keeps **one copy** of each library for the whole computer. Installing a new version replaces the old one for every project.

## Theory

### Where do libraries go?

When you run `pip install pandas`, pip downloads the library and copies it into a folder called `site-packages`. When your code says `import pandas`, Python looks in that folder. One Python means one `site-packages`, shared by everything.

### The idea

What if each project had its **own** `site-packages` folder? Then Project A could keep 1.5 while Project B uses 2.2, and neither would know about the other.

That is all a virtual environment is: **a folder with its own Python command and its own libraries**.

```mermaid
flowchart TD
  P["Python on your computer"] --> A["Project A's environment: pandas 1.5"]
  P --> B["Project B's environment: pandas 2.2"]
```

Think of a shared kitchen. If everyone uses one spice rack, someone will replace your chilli powder. A virtual environment gives each cook their own rack.

### What "activating" does

People often think activation starts something. It does not. It only changes your `PATH`.

`PATH` is the list of folders your terminal searches when you type a command. Activation puts your environment's folder at the front of that list, so typing `python` finds **its** Python first. That is the whole trick.

## Step by step

### 1. Create the environment

```bash
mkdir fraud-detection
cd fraud-detection
python3 -m venv ml-env
```

- `python3 -m venv` means "run Python's built-in `venv` tool".
- `ml-env` is the name of the folder to create. You can choose any name; `.venv` is common.

It prints nothing. In a terminal, silence usually means success.

### 2. Activate it

```bash
source ml-env/bin/activate
```

Your prompt now starts with `(ml-env)`, so you can see which environment you are in.

### 3. Prove that it worked

```bash
which python
```

The answer should end in `ml-env/bin/python`. If it says `/usr/bin/python`, the environment is not active.

```bash
pip list
```

The list is almost empty, because the environment is new:

```text
Package Version
------- -------
pip     26.3
```

### 4. Install something and use it

```bash
pip install pandas
python -c "import pandas; print(pandas.__version__)"
```

### 5. Leave it

```bash
deactivate
python3 -c "import pandas"
```

If you never installed pandas for the whole computer, this now fails with `ModuleNotFoundError`. That is good news: the library stayed inside its environment.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Forgetting to activate | Libraries go to the wrong place | Check with `which python` |
| Moving or renaming the folder | Commands break, because full paths are stored inside | Delete it and create a new one |
| Saving the folder in Git | Thousands of files that only work on your computer | Add `ml-env/` to `.gitignore` |
| Using `sudo pip install` | Can damage the Python that your system relies on | Never do this |

If you see `error: externally-managed-environment`, your system is protecting its own Python. The answer is a virtual environment, not the `--break-system-packages` flag.

## In real projects

- An environment is **disposable**. Never save it; save the list of libraries and rebuild it. [Day 3](../day-03-uv-lockfile/) shows how.
- You do not have to activate it. `ml-env/bin/python script.py` does the same, and is safer in scripts.
- A virtual environment isolates Python libraries only. It does not isolate Python itself or system software. Docker does that, from [Day 50](../../06-docker/day-50-training-image/).

## Check your understanding

<details>
<summary>1. You activated an environment, then opened a second terminal. Is it active there too?</summary>

No. Activation changes `PATH` in one terminal only. Activate it again in the new one.
</details>

<details>
<summary>2. A colleague deleted their <code>ml-env</code> folder. Have they lost their work?</summary>

No. It holds only installed libraries. Their own code lives outside it, and the environment can be rebuilt.
</details>

## Exercises

1. Create two environments and install a different version of `requests` in each. Show that both keep their own version.
2. Open `ml-env/bin/activate` in a text editor and find the line that changes `PATH`.

## Summary

A virtual environment is a folder with its own Python command and libraries. It stops projects from breaking each other. Create one for every project, and never save it in Git.

**Next:** [Day 2](../day-02-jupyterlab-config/) starts a notebook server that others can reach.
