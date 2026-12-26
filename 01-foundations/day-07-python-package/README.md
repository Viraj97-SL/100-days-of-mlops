# Day 7: Package the Fraud-Detection Module

**Time:** 40 minutes · **Tools:** setuptools, build

> The task is now called *Test and Package the Fraud-Detection Module*. The version I completed covered packaging only.

## What you will learn

- What the words module, package, distribution and wheel mean
- How `pyproject.toml` describes a project to the build tools
- How to build a wheel and look inside it
- Why a successful build is not proof that the package works

## The problem

Your fraud-detection code contains a function, `is_night`, which tells you whether a payment happened at night. The training job needs it. So does the web service that scores live payments, and so does a colleague's notebook.

At first, everyone copies the file. Then someone corrects a mistake in one copy, and not in the others. Now training and the live service disagree about what "night" means, and nobody knows why the predictions are strange.

The deployment team asks for one installable package instead. There is a draft `pyproject.toml`, but the result does not follow their standard. You are done when `python3 -m build` creates a file called `fraud_detection-0.1.0-*.whl`, and the package:

- is named `fraud_detection`, version `0.1.0`
- needs Python 3.10 or newer
- lists `scikit-learn`, `pandas` and `numpy` as dependencies
- says clearly which tool builds it

## Theory

### Four words that people mix up

| Word | What it is | Example |
|---|---|---|
| **Module** | One Python file | `features.py` |
| **Package** (import package) | A folder of modules that you can import | `fraud_detection/` |
| **Distribution** | The thing you publish and install, with a name and a version | `fraud_detection` 0.1.0 |
| **Wheel** | A file that contains a distribution, ready to install | `fraud_detection-0.1.0-py3-none-any.whl` |

People say "package" for both the second and the third, which causes confusion. The two can even have different names. The best-known example is in your dependencies: you **install** `scikit-learn`, but you **import** `sklearn`.

### Wheel and source distribution

A build produces two files:

| | Wheel (`.whl`) | Source distribution, or sdist (`.tar.gz`) |
|---|---|---|
| Like | Furniture that is already assembled | A flat pack with instructions |
| Contains | Files in their final form | The source and `pyproject.toml` |
| To install | Copy the files into place | Build a wheel first, then copy |

pip prefers a wheel when there is one that fits, because installing it is faster and needs no build tools.

A wheel is an ordinary zip file. The parts of its name tell you what it fits:

| Part | Meaning |
|---|---|
| `fraud_detection` | The name |
| `0.1.0` | The version |
| `py3` | Works with any Python 3 |
| `none` | Does not depend on Python's internal binary interface |
| `any` | Works on any operating system |

Libraries with compiled code, such as numpy, need a different wheel for each system.

### Who does what in a build

```mermaid
flowchart LR
  P["pyproject.toml + src/"] --> F["build: the frontend"]
  F --> B["setuptools: the backend"]
  B --> W["dist/*.whl and *.tar.gz"]
```

- The **frontend** (`build`) is what you start. It creates a clean temporary environment and installs what the build needs.
- The **backend** (`setuptools`) knows how to turn source files into a wheel. There are other backends, such as Hatchling.

The section `[build-system]` connects them. It says "to build me, install these and call this backend". Leave it out, and build tools fall back to setuptools. That works, but it is a guess about your project. Written down, it is a fact.

The section `[project]` describes the package itself: name, version, Python version and dependencies.

### Why the code is in `src/`

Python looks for imports in the current folder first in many situations, for example when you run `python -c` or `python -m`. Suppose the package folder is directly in the project folder. When you test an import, Python may pick up the **source folder** and not the installed wheel. Your test passes, although the wheel is empty or broken.

With `src/fraud_detection/`, the package is not directly in the project folder. The import works only if the package is really installed. The extra folder makes your test honest.

### Hyphen or underscore?

For pip, `fraud-detection` and `fraud_detection` are the **same name**. But an import name cannot contain a hyphen, because Python would read it as a minus sign. In wheel filenames, a hyphen separates the parts, so build tools change the ones in the name to underscores. I built the package with both spellings and got the same filename.

## Step by step

### 1. Get the draft

The files in `start/` are my own practice version. My notes do not record the lab's original wrong values.

```bash
cp -r start ~/package-practice && cd ~/package-practice
python3 -m venv ~/build-env && source ~/build-env/bin/activate
pip install build
cat pyproject.toml
```

```toml
[project]
name = "fraud-model"
version = "1.0"
requires-python = ">=3.6"
dependencies = ["sklearn", "pandas"]
```

Compare it with the list in the problem. How many differences can you find?

### 2. Build it anyway

```bash
python3 -m build
```

```text
Successfully built fraud_model-1.0.tar.gz and fraud_model-1.0-py3-none-any.whl
```

No error at all. The build tool does not know your team's standard, and it does not check that the dependencies can be installed. Try to install the result in a fresh environment:

```bash
python3 -m venv test-env
test-env/bin/pip install dist/*.whl
```

```text
Collecting sklearn (from fraud-model==1.0)
...
The 'sklearn' PyPI package is deprecated, use 'scikit-learn'
rather than 'sklearn' for pip commands.
```

The installation fails (I have shortened the message). **The person who builds sees success, and the person who installs sees the error.**

### 3. Write the correct file

First, how to build:

```toml
[build-system]
requires = ["setuptools>=61.0", "wheel"]
build-backend = "setuptools.build_meta"
```

setuptools 61.0 is the first version that can read the `[project]` section. An older one would ignore your name and version.

Then, what it is:

```toml
[project]
name = "fraud_detection"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = [
    "scikit-learn",
    "pandas",
    "numpy",
]
```

- `version = "0.1.0"` starts with 0, a common way to say "still early, may change".
- `requires-python` lets pip refuse an unsuitable Python at installation, with a clear message, before anything crashes later.
- `dependencies` are installed automatically together with your package.

You do not have to say where the code is. setuptools finds packages in `src/` by itself.

The complete file is [`solution/pyproject.toml`](solution/pyproject.toml).

### 4. Build again, starting clean

```bash
rm -rf dist build src/*.egg-info test-env
python3 -m build
ls dist/
```

```text
fraud_detection-0.1.0-py3-none-any.whl
fraud_detection-0.1.0.tar.gz
```

Remove the old files first. Otherwise the old wheel stays in `dist/`, and someone may ship the wrong one. The `*.egg-info` folder is setuptools' notebook. It is created again at each build, so keep it out of Git.

### 5. Look inside the wheel

```bash
unzip -l dist/*.whl
```

```text
   31  fraud_detection/__init__.py
  124  fraud_detection/features.py
  154  fraud_detection-0.1.0.dist-info/METADATA
   91  fraud_detection-0.1.0.dist-info/WHEEL
   16  fraud_detection-0.1.0.dist-info/top_level.txt
  494  fraud_detection-0.1.0.dist-info/RECORD
```

I have left out the dates. The first two lines are your code. `METADATA` holds the name, version and dependencies, and `RECORD` lists every file.

### 6. Install it and use it

```bash
python3 -m venv test-env
test-env/bin/pip install dist/*.whl
test-env/bin/python -c "from fraud_detection.features import is_night; print(is_night(23), is_night(12))"
```

```text
True False
```

This is the real proof: a new environment, no copied files, and the code works. pip also installed scikit-learn, pandas and numpy without being asked.

## Break it on purpose

Move the code away and build again:

```bash
mv src/fraud_detection hidden-code
rm -rf dist build src/*.egg-info
python3 -m build --wheel
unzip -l dist/*.whl
```

The build still says `Successfully built fraud_detection-0.1.0-py3-none-any.whl`. The filename is perfect. But the wheel holds only the `dist-info` files, and **no code**. If you check only the filename, you will not notice. That is why the repo's [test](../../tests/test_foundations.py) also looks inside.

Move the folder back with `mv hidden-code src/fraud_detection`.

## Common mistakes

| Mistake | Result |
|---|---|
| `sklearn` in the dependencies | The build works, the installation fails |
| Forgetting `__init__.py` | The folder may be treated differently by some tools ([Day 4](../day-04-project-structure/)) |
| Testing in the environment you develop in | A missing dependency stays hidden, because you already have it |
| Shipping everything in `dist/` without cleaning it | Old wheels travel with the new one |

## In real projects

- **Never publish different code under the same version.** Two servers would both say "0.1.0" and behave differently. Raise the version for each release.
- **Loose limits in a library, exact versions in the application.** If your library demands exactly `pandas==2.2.1`, it cannot be installed next to one that needs 2.2.3. The application that uses it has a lockfile ([Day 3](../day-03-uv-lockfile/)).
- **Prefer the hyphen in public names.** `fraud-detection` is the more common style on PyPI, the public package index. The import name stays `fraud_detection`.
- **Test the installed wheel in CI**, in a clean environment, and not only the source folder.

## Check your understanding

<details>
<summary>1. You run <code>pip install scikit-learn</code> and then <code>import scikit-learn</code>. Why does it fail?</summary>

`scikit-learn` is the distribution name. The import package is called `sklearn`. A hyphen is not even allowed in an import name.
</details>

<details>
<summary>2. The build succeeded. Name two things that can still be wrong.</summary>

The wheel may not contain your code, and its dependencies may not exist or may not install. Look inside it, and install it in a clean environment.
</details>

<details>
<summary>3. What does the <code>src/</code> folder protect you from?</summary>

From testing the source folder by accident when you think you are testing the installed package.
</details>

## Exercises

1. Set `requires-python = ">=3.99"`, build the wheel and install it. Read pip's message.
2. Change `is_night`, raise the version to `0.1.1`, build, and upgrade the package in `test-env`. How can you check which version is installed?
3. Rename the wheel's copy to `.zip`, open it and read `METADATA`. Which lines came from your `pyproject.toml`?

## Summary

A package lets many projects share one copy of the code, with a version number. `[build-system]` says how to build it, and `[project]` says what it is. A build that succeeds proves little, so look inside the wheel and install it somewhere clean.

**Next:** [Day 8](../day-08-pre-commit/) runs your checks automatically before each commit.
