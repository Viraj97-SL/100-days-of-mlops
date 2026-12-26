# Module 2: Data Version Control with DVC (Days 10-19)

Git remembers every version of your code. In machine learning that is only half of the story, because a model is made from code **and data**. This module teaches you to version data, models and whole pipelines with **DVC** (Data Version Control), a free tool that works next to Git.

## Who this is for

You can use a terminal and you know basic Git: `add`, `commit`, `branch` and `checkout`. You do not need to know any machine learning or cloud storage. Every new term is explained when it first appears.

## The story

Your team trains a **fraud-detection model**: a program that looks at a card payment and decides whether it looks like fraud. One morning somebody asks: "Which data was the model from last month trained on?" Nobody knows. The file was called `transactions.csv` then, and it is called `transactions.csv` now, but the contents have changed twice.

Over ten days you build a project in which that question always has an exact answer.

## What you need

- Python 3.10 or later, and Git
- A terminal. On Windows, use [WSL](https://learn.microsoft.com/windows/wsl/install)
- About 100 MB of free disk space for the data and models, plus the Python libraries
- No cloud account. A normal folder on your laptop plays the part of the shared storage. The lessons explain what changes when you use real object storage

I wrote and ran these steps with DVC 3.68. A later version may word its messages differently.

## The lessons

Days 10 to 18 build **one project**, step by step. Day 19 starts a new one and uses everything you learned.

| Day | Question it answers |
|---|---|
| [10](day-10-dvc-init/) | Why should I not put data in Git, and what do I use instead? |
| [11](day-11-track-dataset/) | Someone committed a dataset to Git. How do I repair that? |
| [12](day-12-dvc-remote-push/) | How do I share data with the team? |
| [13](day-13-dvc-pull/) | I cloned the project. Where is the data, and where do passwords go? |
| [14](day-14-dvc-pipeline/) | How do I run many scripts in the right order, and only when needed? |
| [15](day-15-dvc-params/) | How do I change a model setting without editing code? |
| [16](day-16-dvc-metrics/) | How do I keep a score together with the model that earned it? |
| [17](day-17-dvc-experiments/) | How do I try many settings and choose one honestly? |
| [18](day-18-data-branches/) | How do I go back to last month's data? |
| [19](day-19-dvc-capstone/) | How do I release a complete pipeline that a stranger can reproduce? |

## How the files work

The lessons assume that you cloned this repository into your home folder, as `~/100-days-of-mlops`. If it is somewhere else, change that part of the commands.

- `start/` holds files that you copy into your own project. Some are **broken on purpose**. I wrote these scripts for the lessons, because the original lab's scripts are not mine to share.
- `solution/` holds the correct configuration.

The data is made up. The generator uses a fixed seed, so you should get the same file as me.

## Starting in the middle

You can begin on any day. The block below builds the project up to the end of Day 16. **Stop before the day you want to start with.** Days 17 and 18 need all of it.

```bash
LESSONS=~/100-days-of-mlops/02-dvc

# Day 10
cp -r $LESSONS/day-10-dvc-init/start ~/fraud-detection
cd ~/fraud-detection
python3 -m venv ml-env && source ml-env/bin/activate
pip install -r requirements.txt
git init -b main
printf 'ml-env/\n__pycache__/\n' > .gitignore
git add . && git commit -m "Initial commit"
dvc init && git commit -m "Initialize DVC"

# Day 11
python make_transactions.py data/raw/transactions.csv
dvc add data/raw/transactions.csv
git add data && git commit -m "Track transactions dataset with DVC"

# Days 12 and 13
dvc remote add -d storage ../dvc-storage
dvc push
git commit -am "Configure the shared DVC remote"

# Day 14
cp -r $LESSONS/day-14-dvc-pipeline/start/src .
cp $LESSONS/day-14-dvc-pipeline/solution/dvc.yaml .
dvc repro
git add . && git commit -m "Add the data pipeline"

# Day 15
cp -r $LESSONS/day-15-dvc-params/start/. .
cp $LESSONS/day-15-dvc-params/solution/params.yaml .
dvc repro
git add dvc.yaml dvc.lock params.yaml src models/.gitignore
git commit -m "Add training with a tracked parameter"

# Day 16
cp $LESSONS/day-16-dvc-metrics/solution/dvc.yaml .
dvc repro
git add . && git commit -m "Track the scores as a DVC metric"
dvc push
```

## The whole module in one picture

```mermaid
flowchart LR
  G["Git: code, pointers, settings, scores"] ---|"same project"| D["DVC cache: data and models"]
  G -->|"git push"| H["GitHub"]
  D -->|"dvc push"| S["Shared storage"]
```

Two tools, two kinds of file, and one small text file that ties them together. Start with [Day 10](day-10-dvc-init/).
