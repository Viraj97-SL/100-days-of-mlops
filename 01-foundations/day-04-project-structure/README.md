# Day 4: Create a Standard ML Project Structure

**Time:** 25 minutes · **Tools:** Bash

> KodeKloud has since replaced this task with *Add a .gitignore and Untrack Committed Artifacts*. This lesson teaches the version I completed, and adds a short part on `.gitignore`.

## What you will learn

- Why a standard layout saves time
- What each folder in an ML project is for
- How Python finds your code, and what `__init__.py` does
- How to clean up a messy project safely

## The problem

You open a colleague's project and see this:

```text
fraud-detection/
├── final.ipynb
├── final_v2_REALLY_final.ipynb
├── data.csv
├── data_clean.csv
├── model.pkl
├── stuff.py
└── src/
    ├── feature/
    └── util/
```

Which notebook is the right one? Which data trained the model? Where would you add a test?

The team has a standard layout. Your task is to make the project match it exactly.

## Theory

### Convention beats cleverness

When you rent a car, the brake pedal is where you expect it. You do not read the manual. A standard layout does the same for code: anyone can open any project and know where to look.

It also helps tools. A test runner looks in `tests/`. A CI system looks for `requirements.txt`. If files are where tools expect them, you need less configuration.

### The layout

```text
fraud-detection/
├── data/
│   ├── raw/          the original data
│   └── processed/    data your code has cleaned
├── models/           trained models
├── notebooks/        experiments
├── src/              code that must work
│   ├── data/         loading and cleaning
│   ├── features/     turning data into model inputs
│   ├── models/       training and evaluation
│   └── utils/        small shared helpers
├── tests/            checks for the code in src
├── configs/          settings, such as model parameters
├── requirements.txt
└── README.md
```

Three rules matter more than the names:

**1. Raw data is read-only.** If your cleaning code has a bug, you can delete `processed/` and run it again. If you overwrote the original, it is gone.

**2. Notebooks explore, `src/` delivers.** Notebooks are perfect for trying ideas. But their cells can be run in any order, which makes them hard to test and repeat. When an idea works, move the code to `src/`.

**3. Settings live outside the code.** Changing the number of trees in a model should not mean editing a Python file.

### What `__init__.py` does

You want to write:

```python
from src.features.build import is_night
```

A folder that contains a file named `__init__.py` is a Python **package**, which means its code can be imported. The file can be empty; its presence is the signal.

Newer versions of Python can often import without it, but some tools behave differently when it is missing. Adding it avoids surprises.

## Step by step

### 1. Create a messy project

```bash
mkdir -p ~/layout-practice && cd ~/layout-practice
mkdir -p src/feature src/util
echo "def is_night(hour): return hour >= 22" > src/feature/time.py
echo "sklearn" > requirements.txt
```

### 2. Look before you change anything

```bash
find . -not -path './.git*' | sort
```

Notice `feature` and `util`. The standard says `features` and `utils`. One letter is enough to break an import.

### 3. Create the folders

```bash
mkdir -p data/raw data/processed models notebooks tests configs
mkdir -p src/data src/features src/models src/utils
```

`-p` does two things: it creates parent folders as needed, and it does not complain if a folder already exists.

### 4. Mark the packages

```bash
touch src/{data,features,models,utils}/__init__.py
```

The curly brackets are a shortcut. The shell turns this into four separate file names.

### 5. Write the two files

```bash
printf 'scikit-learn\npandas\nnumpy\nmlflow\n' > requirements.txt
echo "# fraud-detection" > README.md
```

The library is installed as `scikit-learn`, although you import it as `sklearn`.

### 6. Check, and find the surprise

```bash
ls src
```

```text
data  feature  features  models  util  utils
```

## What went wrong for me

I thought I was finished here. I had created every correct folder, but the **wrong ones were still there**, so I had both `feature` and `features`.

`mkdir -p` adds what is missing. It never removes what should not be there. I had checked that my command worked, not that the result matched the goal.

### Cleaning up safely

In the lab, I ran:

```bash
rm -rf src/feature src/util
```

`-r` means "folders and everything in them". `-f` means "do not ask". There is **no recycle bin**: the files are gone.

In our practice project, that would delete `time.py`, a real piece of code. So look first, then move what matters:

```bash
ls -R src/feature src/util
mv src/feature/time.py src/features/
rmdir src/feature src/util
```

`rmdir` is the careful version: it refuses to delete a folder that is not empty.

## Bonus: what should not be in Git?

Git is for text that people write. Keep these out by listing them in a file called `.gitignore`:

```text
data/
models/
ml-env/
__pycache__/
.env
```

If a file is **already** in Git, adding it to `.gitignore` changes nothing. You must also untrack it:

```bash
git rm --cached data/raw/transactions.csv
```

[Day 11](../../02-dvc/day-11-track-dataset/) explores this in detail, including why the file is still in the history.

## Common mistakes

| Mistake | Result |
|---|---|
| Committing empty folders | Git ignores them. Add an empty `.gitkeep` file |
| Putting everything in `utils/` | It becomes a drawer full of unrelated things |
| Passwords in `configs/` | They end up in Git. Use environment variables or a secrets tool |

## In real projects

Do not build this by hand each time. [Day 9](../day-09-cookiecutter/) creates it with one command.

## Check your understanding

<details>
<summary>1. You find a wrong value in <code>data/raw/transactions.csv</code>. What do you do?</summary>

Leave the file alone, and correct the value in your cleaning code. The fix is then visible, repeatable and explained.
</details>

<details>
<summary>2. Why is <code>rmdir</code> safer than <code>rm -rf</code>?</summary>

It only removes empty folders. If you forgot a file, it stops instead of deleting it.
</details>

## Exercises

1. Write a short script that checks whether every required folder exists, and lists any **extra** folders in `src/`.
2. Take one of your own old projects and sort its files into this layout. Which file was hardest to place, and why?

## Summary

A standard layout helps people and tools find things. Keep raw data untouched, move working code out of notebooks, and always compare the final result with the goal.

**Next:** [Day 5](../day-05-makefile/) runs the whole project with one command.
