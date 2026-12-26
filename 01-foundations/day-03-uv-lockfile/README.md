# Day 3: Fix a Broken uv Lockfile Specification

**Time:** 35 minutes · **Tools:** uv

## What you will learn

- What dependencies and version numbers mean
- Why `pip install pandas` can give two people different results
- The difference between a wish list and a lockfile
- How to read a resolver's error message

## The problem

Your model gives 91% accuracy on your laptop. On the server, the same code and the same data give 88%. You compare everything and find the cause: the server installed a newer version of one library.

The team wants to prevent this with a **lockfile**. A teammate started one, but it does not work. The file must:

- list exactly four libraries: `scikit-learn`, `mlflow`, `pandas` and `numpy`
- give each one a version limit that can actually be met

## Theory

### Libraries need other libraries

A library that your project needs is a **dependency**. Dependencies have dependencies of their own. You ask for `mlflow`, and it needs `flask`, which needs `werkzeug`, and so on. These hidden ones are called **transitive dependencies**.

In this lesson, four libraries turn into **86**.

### Version numbers

Most libraries use three numbers, such as `2.3.1`:

| Part | Changes when | Risk to you |
|---|---|---|
| **2** (major) | Something old was removed or changed | High |
| **3** (minor) | A feature was added | Low |
| **1** (patch) | A bug was fixed | Very low |

You can say which versions you accept:

| Written as | Meaning |
|---|---|
| `pandas` | Any version |
| `pandas>=2.0` | 2.0 or newer, with no upper limit |
| `pandas>=2.0,<3` | Any version 2 |
| `pandas==2.2.1` | Exactly this one |

### Why the result keeps changing

`pandas>=2.0` means "the newest one available **today**". Install in January and you may get 2.2. Install in June and you may get 3.0. Your file did not change, but your project did.

### Two files, two jobs

| File | Who writes it | Contents |
|---|---|---|
| `requirements.in` | You | The few libraries you want, with loose limits |
| `requirements.txt` | A tool | **Every** library, with exact versions |

The first is a shopping list: "milk, bread". The second is the receipt: this brand, this size, this barcode. Anyone with the receipt can buy exactly the same things.

The tool that turns one into the other is a **resolver**. It searches for a set of versions in which every library is happy with all the others. **uv** is a very fast one.

## Step by step

### 1. Look at the broken file

```bash
cp -r start ~/uv-practice && cd ~/uv-practice
pip install uv
cat requirements.in
```

```text
scikit-lern>=1.2.0
mlflow
pandas>=99.0
flask>=2.0
```

Before you run anything, try to find the mistakes. There are four problems.

### 2. Let uv find the first one

```bash
uv pip compile requirements.in -o requirements.txt
```

```text
error: No solution found when resolving dependencies
  cause: Because scikit-lern was not found in the package registry and you
  require scikit-lern>=1.2.0, we can conclude that your requirements are
  unsatisfiable.
```

Read it slowly. It is written like a proof: *because* this is true, *we can conclude* that. The cause comes first: there is no library called `scikit-lern`.

Correct the spelling to `scikit-learn` and run it again.

### 3. The second error

```text
  cause: Because only pandas<=3.1.2 is available and you require pandas>=99.0,
  we can conclude that your requirements are unsatisfiable.
```

This message even tells you the newest version that exists. Version 99 does not.

### 4. The mistakes uv cannot find

Fix that, and uv succeeds. But the file is still wrong:

- `numpy` is missing
- `flask` should not be there
- `mlflow` has no version limit

No tool can tell you this, because only you know what your project needs. **A file can be valid and still be wrong.**

### 5. The corrected file

```text
scikit-learn>=1.2.0
mlflow>=2.3.0
pandas>=2.0.0
numpy>=1.24.0
```

```bash
uv pip compile requirements.in -o requirements.txt
```

```text
Resolved 86 packages in 299ms
```

### 6. Read the lockfile

```text
joblib==1.6.0
    # via scikit-learn
```

`==` fixes the exact version. The comment tells you **why** it is there: scikit-learn needs it. That is very useful when you wonder where a library came from.

### 7. Use it

```bash
uv pip install -r requirements.txt
```

Everyone who runs this gets the same 86 versions.

## A trap in the lab's own answer

Look at `mlflow>=2.3.0` again. When I ran this, it installed MLflow **3.19**, a new major version that may not work with code written for version 2.

The lockfile protects you today. But the next time someone rebuilds it, the project could jump to a new major version without anyone deciding that. A safer line is:

```text
mlflow>=2.3,<3
```

## Common mistakes

| Mistake | Why it hurts |
|---|---|
| Editing `requirements.txt` by hand | Your change is lost at the next compile. Edit `requirements.in` |
| Saving only `requirements.in` in Git | Everyone gets different versions again |
| Making the lockfile on a Mac for a Linux server | Some libraries differ between systems. Use `--python-platform linux` |

## In real projects

- Add `--generate-hashes`. Each library then has a fingerprint, so a file that was tampered with is rejected.
- Update the lockfile regularly, in its own pull request, and run your tests on it. An old lockfile also keeps old security problems.

## Check your understanding

<details>
<summary>1. Which file do you install from, and which do you edit?</summary>

Edit `requirements.in`. Install from `requirements.txt`.
</details>

<details>
<summary>2. You add one library, and ten lines change in the lockfile. Is something wrong?</summary>

No. The new library brought its own dependencies. The `# via` comments show which ones.
</details>

<details>
<summary>3. Does a lockfile guarantee the same model accuracy?</summary>

No, but it removes one major cause of differences. You also need the same data and fixed random seeds. See [Day 32](../../04-training/day-32-reproducible-training/).
</details>

## Exercises

1. Ask for `pandas>=2` together with `numpy<1.20`. Read the error and explain it in your own words.
2. Compile the file with and without an upper limit on `mlflow`. Compare the two lockfiles.

## Summary

Loose limits say what you want. A lockfile records what you got, down to the last hidden dependency. Keep both in Git, edit the first, and install from the second.

**Next:** [Day 4](../day-04-project-structure/) decides where each file belongs.
