# Module 3: MLflow (Days 20-30)

You train a model, change one setting, and train it again. A week later there are forty results, and nobody remembers which settings gave the good one. MLflow is a tool that remembers. In this module you use it to record training, choose the best model, give it a version, and put it behind a web address.

## Who this is for

You can run a Python script and use a terminal. You do not need to know MLflow, databases or machine learning theory. Every term is explained when it first appears.

## The story

You work on a team that builds a **fraud-detection model**: a program that looks at a card payment and decides whether it looks like fraud. So far, results live in a spreadsheet, in file names such as `model_final_v2_really.pkl`, and in people's heads. Over eleven days you replace that with one shared system:

```mermaid
flowchart LR
  A["Train and record (20-24)"] --> B["Version the best model (25)"]
  B --> C["Protect its inputs (26-27)"]
  C --> D["Repeat and store safely (28-29)"]
  D --> E["Serve and monitor (30)"]
```

## What you need

- Python 3.10 or later and a terminal. On Windows, use [WSL](https://learn.microsoft.com/windows/wsl/install)
- About 2 GB of free disk space
- Day 29 also uses SeaweedFS, a free storage server. Docker is optional

## Set up once

From the main folder of this repository:

```bash
export REPO="$PWD"
mkdir -p ~/mlflow-lab
cd ~/mlflow-lab
python3 -m venv env
source env/bin/activate
pip install "mlflow>=3,<4" scikit-learn pandas
python "$REPO/practice/make_data.py" .
```

This creates a working folder outside the repository, installs MLflow in its own [virtual environment](../01-foundations/day-01-virtual-environments/), and writes some made-up payment data into `data/`.

[Day 20](day-20-mlflow-server/) starts the server. Every later lesson talks to it.

## Every time you open a new terminal

```bash
cd ~/mlflow-lab
source env/bin/activate
export REPO=/path/to/100-days-of-mlops
export MLFLOW_TRACKING_URI=http://localhost:5000
```

Replace the `REPO` path with your own. The last line matters most. **`MLFLOW_TRACKING_URI` is the address of your MLflow server.** No script in this module contains the address. They all read it from this variable, so the same script works on a laptop and against a company server.

If you forget it, MLflow does not complain. It records your work somewhere else, usually in a new `mlflow.db` file in the current folder, and your server stays empty.

## The lessons

| Day | Question it answers |
|---|---|
| [20](day-20-mlflow-server/) | Where do experiment records live, and how do I start the server? |
| [21](day-21-log-experiment/) | How do I record one training run? |
| [22](day-22-organize-experiments/) | How do I keep different projects apart? |
| [23](day-23-triage-runs/) | How do I find the best run among many? |
| [24](day-24-autologging/) | Can MLflow record things without my help? |
| [25](day-25-model-registry/) | Which model is in production, and how do I change it? |
| [26](day-26-model-signature/) | How do I stop a model from accepting bad input? |
| [27](day-27-registry-preprocessing/) | Why can the same payment get two different answers? |
| [28](day-28-mlflow-project/) | How can a colleague repeat my training with one command? |
| [29](day-29-remote-artifact-store/) | Where do the model files go when a team shares a server? |
| [30](day-30-serve-and-monitor/) | How do I put a model online and know that it is healthy? |

Do them in order the first time. Later days reuse the runs and models from earlier ones.

## About the code

- The solutions are compact versions that I rewrote around each fix. They do not copy the lab's starter code.
- Some days have a `start/` folder. It holds practice material I wrote for these lessons, such as a script that creates ten runs to sort through.
- I checked the outputs in these pages with MLflow 3.19 and scikit-learn 1.10. With other versions, some messages and menu names will differ.
