# Day 60: Package a Model as a BentoML Service

**Time:** 40 minutes · **Tools:** BentoML, scikit-learn

## What you will learn

- Why a loose `model.pkl` file causes trouble in a team
- What a model store is, and what a tag means
- How BentoML builds a web server from one Python method
- What it does not do for you

## The problem

On Days 57 and 58 you wrote a web server by hand, and pointed it at a file called `model.pkl`. Now imagine a year later. There are six models. Each has its own server with its own copy of the same code: load the file, start the server, write a health check, add documentation. The files are called `model.pkl`, `model_new.pkl` and `model_final.pkl`, and nobody is sure which one is live.

The team decides to use **BentoML**, a tool made for serving models. The fraud model is already saved in BentoML's store, and a service file exists. One part is missing: the method that takes a payment and returns a prediction.

You are done when the service answers on port **3000**, two different payments get two different answers, and you can name the exact model version that it uses.

## Theory

### What a serving framework does

Flask and FastAPI are general tools. They can serve anything, and know nothing about models. A **model-serving framework** knows what you are trying to do, and brings the repetitive parts with it:

| Part | Flask | FastAPI | BentoML |
|---|---|---|---|
| Web server | you choose one | Uvicorn | included |
| Input types checked | by hand | yes | yes |
| Input ranges checked | by hand | `Field(ge=0)` | not from plain type hints |
| Documentation page | no | `/docs` | `/` |
| Health checks | by hand | by hand | `/healthz`, `/readyz` |
| Metrics | extra library | extra library | `/metrics` |
| Stores model versions | no | no | yes |

The price is a new tool to learn, and a little less freedom.

### The model store

A **model store** is a library for models, in the sense of a building with shelves. You hand in a model and get back a unique label. On your machine, the store is a folder (`~/bentoml` by default).

The label is a **tag** with two halves:

```text
fraud_detector:wpjdaniazkbws5or
└── name       └── version
```

BentoML creates the version. When you save again, the old version stays, and a new one stands next to it. So "which model is this?" has an exact answer.

There is also a moving label, `fraud_detector:latest`, which always means the most recently saved version. That is handy while you work. In production it is a risk: if someone saves a new experiment, the next restart serves it, and nobody decided that.

```mermaid
flowchart LR
  T["Training script"] -->|"save_model"| S[("Model store")]
  S --> V1["fraud_detector:wmch6..."]
  S --> V2["fraud_detector:wpjda..."]
  L["latest"] -.-> V2
  V2 -->|"load_model"| F["FraudService"] --> A["POST /predict"]
```

This is close to the MLflow registry from [Day 25](../../03-mlflow/day-25-model-registry/). MLflow's strength is recording experiments. BentoML's is serving.

### A service is a class

In BentoML you write a normal Python class, and mark it with decorators:

- `@bentoml.service` on the class says "this is a web service".
- `@bentoml.api` on a method says "make this method an endpoint".

BentoML reads the method's name, its parameters and their type hints. A method called `predict` becomes `POST /predict`, and `amount: float` becomes a required number in the JSON body.

## Step by step

### 1. Prepare

After [Set up once](../README.md#set-up-once):

```bash
source ~/serving-env/bin/activate
pip install bentoml
```

I tested with BentoML 1.4 on Python 3.12.

### 2. Put a model in the store

In `~/serving-practice`, save this as `save_model.py`:

```python
import bentoml
import joblib

model = joblib.load("models/model.pkl")
saved = bentoml.sklearn.save_model("fraud_detector", model)
print("saved", saved.tag)
```

`bentoml.sklearn` is the part that knows how to save scikit-learn models. You choose the name, and BentoML adds the version. Run it **twice**:

```bash
cd ~/serving-practice
python save_model.py
python save_model.py
bentoml models list
```

```text
saved fraud_detector:wmch6vaazkxk7klr
saved fraud_detector:wpjdaniazkbws5or
 Tag                           Module           Size        Creation Time
 fraud_detector:wpjdaniazkbw…  bentoml.sklearn  399.41 KiB  2026-12-26 01:21:40
 fraud_detector:wmch6vaazkxk…  bentoml.sklearn  399.41 KiB  2026-12-26 01:21:38
```

Both versions are there. Nothing was overwritten. Your versions will have other letters.

### 3. Read the service

Open [`solution/service.py`](solution/service.py):

```python
@bentoml.service(traffic={"timeout": 10})
class FraudService:
    model_ref = bentoml.models.BentoModel("fraud_detector:latest")
```

`timeout: 10` gives up on a request after 10 seconds, so one stuck request cannot wait for ever. `model_ref` names the model. Because it is declared in the class, BentoML also knows to include that model when you package the service.

```python
    def __init__(self) -> None:
        self.model = bentoml.sklearn.load_model(self.model_ref)
```

`__init__` runs once per server process, at startup. As on Day 57, the model is loaded once and not for every request.

```python
    @bentoml.api
    def predict(self, amount: float, hour: int, num_tx_past_day: int) -> dict:
        row = [[amount, hour, num_tx_past_day]]
        return {"is_fraud": int(self.model.predict(row)[0])}
```

The missing method. It has the same two rules as before: the training order of the columns, and `int(...)`, because JSON does not know NumPy numbers. There is no code for routes, JSON or status codes.

### 4. Start it

From this lesson's folder:

```bash
cd solution
bentoml serve service:FraudService --port 3000
```

`service:FraudService` means "in `service.py`, the class `FraudService`". Wait for this line:

```text
Service FraudService initialized
```

### 5. Ask it

In a second terminal:

```bash
curl -X POST http://localhost:3000/predict -H 'Content-Type: application/json' \
  -d '{"amount":3200,"hour":23,"num_tx_past_day":5}'
curl -X POST http://localhost:3000/predict -H 'Content-Type: application/json' \
  -d '{"amount":25.5,"hour":10,"num_tx_past_day":1}'
```

```text
{"is_fraud": 1}
{"is_fraud": 0}
```

Open `http://localhost:3000` in a browser to see the documentation page.

The [tests](../../tests/test_serving.py) do the same without a network: they save a model, start the service in memory and score two payments.

### 6. Find the limits

| Request | Result |
|---|---|
| A field is missing | `400`, "Field required" |
| `"amount": "lots"` | `400`, "Input should be a valid number" |
| `"hour": 25` | **`200`**, and a prediction |

The last row is the important one. The type hint `int` checks that 25 is a whole number. It does not know that a day has 24 hours. On [Day 58](../day-58-fastapi/), `Field(ge=0, le=23)` refused it. Here you must add the rule yourself.

## Break it on purpose

Stop the server. Train a different model, save it under the same name, and start the server again without changing any code. For example, change `models/model.pkl` to `models/model_v1.pkl` in `save_model.py` and run it.

The service now uses the new model, because `latest` moved. No file in your project changed, so Git shows nothing. If the new model is worse, how would you find out? This is why production should name an exact version.

## Common mistakes

| Mistake | Result |
|---|---|
| `latest` in production | The model can change without a decision |
| Expecting type hints to check ranges | `hour: 25` is accepted |
| Keeping a history in `self.something` | Each process has its own list, and all are lost at restart |
| Assuming a colleague has your models | The store is a folder on **your** computer |

## In real projects

- **Use an exact version**, such as `fraud_detector:wpjdaniazkbws5or`, so testing and production use the same model.
- **Package the service.** `bentoml build` collects the code, the libraries and the model in one unit, called a **Bento**. `bentoml containerize` turns that into a container image, which you can deploy anywhere. I have not run these two steps for this lesson.
- **Do not keep state in memory.** It is tempting to keep recent predictions in a list on `self`. With several worker processes, each one has its own list, and a restart empties them all. Use a log or a database.
- **Choose the tool for the team.** For one small model, FastAPI is enough. BentoML pays off when you serve many.

## Check your understanding

<details>
<summary>1. You save a model twice under the same name. Is the first one lost?</summary>

No. Each save creates a new version. Only the label `latest` moves.
</details>

<details>
<summary>2. Where does the path <code>/predict</code> come from?</summary>

From the name of the method. Rename the method, and the address changes with it, which would break your clients.
</details>

<details>
<summary>3. The service works on your laptop, but on the server it says the model does not exist. Why?</summary>

The model store is a local folder. The server has its own, and it is empty. Package the service together with its model, or copy the model there.
</details>

## Exercises

1. Make `predict` refuse an hour outside 0 to 23. Raise a `ValueError` first, then `bentoml.exceptions.InvalidArgument`. One gives the client `500` and the other `400`. Which one is right, and why?
2. Replace `latest` with one of your exact versions. Repeat "Break it on purpose" and see that nothing changes.
3. Return the model's tag with each answer.

## Summary

BentoML stores models with versions, and builds a server from an ordinary method. You write the prediction, and it adds the endpoint, type checks, documentation and health checks. Ranges are still your job, and so is choosing an exact model version.

**Next:** [Day 61](../day-61-portainer/) deploys a model container from a web page, and looks at what the page hides.
