# Module 7: Serving (Days 57-66)

A trained model is a file. It does nothing until someone asks it a question. This module is about letting other people and programs ask, safely and reliably. That is called **serving**.

## Who this is for

You can write a small Python script and use a terminal. You do not need to know anything about web servers, APIs or networks. Every term is explained when it first appears. Days 61, 64 and 66 use Docker. If containers are new to you, do [Module 6](../06-docker/) first.

## The story

The fraud model is trained and it works in a notebook. Now the payment system wants to use it. It is a different program, written by a different team, running on a different computer.

You start with one small web server. Then the questions arrive. What if someone sends nonsense? What about a million payments at once? How do we try a new model without risking every customer? Who is allowed to call it, and how do we know it is healthy? Each day answers one of them, and Day 66 puts the answers together.

```mermaid
flowchart LR
  A["Days 57-58: one API"] --> B["Day 59: many rows at once"]
  B --> C["Days 60-61: package and deploy"]
  C --> D["Day 62: compare two models"]
  D --> E["Day 63: slow work in the background"]
  E --> F["Day 64: many models, one door"]
  F --> G["Day 65: release in steps"]
  G --> H["Day 66: the whole stack"]
```

## Four ways to serve a model

| Way | How it works | Good for | Day |
|---|---|---|---|
| Online | One request, one answer, straight away | Deciding while a customer waits at the till | [57](day-57-flask-api/), [58](day-58-fastapi/) |
| Batch | A program scores a whole file on a schedule | Nightly reports, scoring every customer | [59](day-59-batch-predictions/) |
| Asynchronous | You get a ticket now and collect the answer later | Slow models | [63](day-63-async-redis/) |
| Streaming | The model reads events as they flow past | Very large, continuous traffic | Not covered here |

## The lessons

| Day | Question it answers |
|---|---|
| [57](day-57-flask-api/) | How can another program ask my model a question? |
| [58](day-58-fastapi/) | How do I reject bad input without writing every check by hand? |
| [59](day-59-batch-predictions/) | How do I score a whole file, and why does column order matter? |
| [60](day-60-bentoml/) | Can a tool build the server around my model? |
| [61](day-61-portainer/) | What really happens when I deploy a container from a web page? |
| [62](day-62-ab-testing/) | Which of two models is better on real traffic? |
| [63](day-63-async-redis/) | What if the answer takes too long to wait for? |
| [64](day-64-api-gateway/) | How do I offer many models at one address? |
| [65](day-65-canary-rollout/) | How do I release a new model without betting everything on it? |
| [66](day-66-production-stack/) | How do all the parts fit together, and how do I find the broken one? |

## Set up once

You need Python 3.10 or later, and `curl`, which most systems already have. On Windows, use [WSL](https://learn.microsoft.com/windows/wsl/install).

Run this from the root folder of this repository:

```bash
python3 -m venv ~/serving-env
source ~/serving-env/bin/activate
pip install flask fastapi uvicorn pandas scikit-learn joblib redis
python practice/make_data.py ~/serving-practice
```

The first two lines create and activate a virtual environment, a private place for this module's libraries ([Day 1](../01-foundations/day-01-virtual-environments/) explains why). The last line creates made-up payments and three small models in `~/serving-practice`. Activate the environment again in every new terminal.

Every model takes the same three numbers, **in this order**: `amount`, `hour` and `num_tx_past_day` (the number of transactions in the past day). It answers `1` for "looks like fraud" and `0` for "looks fine".

## About the solutions

The solutions are compact versions that I rewrote around each fix. They do not copy the lab's starter code. The [tests](../tests/test_serving.py) train a tiny model on made-up data, so everything runs without the lab's files.

The sample outputs in these lessons come from local runs with the practice models. Where something was not run again, the lesson says so. Your results can differ slightly with other library versions.
