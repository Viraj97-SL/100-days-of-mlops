# Day 57: Serve an ML Model with Flask

**Time:** 45 minutes · **Tools:** Flask, scikit-learn, curl

## What you will learn

- What "serving a model" means
- What an API is, and how HTTP requests and responses work
- How to turn a model file into a small web service
- Why a missing value must cause an error, not a guess

## The problem

The fraud model is a file called `model.pkl`. A data scientist can load it in Python and get an answer. But the program that needs the answer is the **payment system**. It is written in another language, it runs on another computer, and it cannot open a Python file.

A colleague has started a small web server to bridge the gap. Two things are wrong with it:

1. It listens on the wrong port, so nobody can reach it.
2. The part that should ask the model, `/predict`, was never written.

You are done when any program on the network can send a payment to port **8085** and get back "fraud" or "not fraud", and when two different payments can get two different answers.

## Theory

### What serving means

**Training** a model produces a file. **Serving** a model means keeping it loaded in a running program that answers questions from others. The answer is called a **prediction**, and making one is also called **inference** or **scoring**.

Think of a doctor. Training is medical school: long, expensive, done once in a while. Serving is the clinic: the door is open, people come in with questions, and each one needs an answer now.

This lesson does **online** serving: one question, one immediate answer. [Day 59](../day-59-batch-predictions/) scores whole files (**batch**), and [Day 63](../day-63-async-redis/) handles answers that take too long to wait for (**asynchronous**).

### What an API is

An **API** (application programming interface) is an agreement about how one program may ask another for something. A restaurant menu is a fair comparison. It tells you what you can order and how to ask. You do not need to know how the kitchen works.

The payment team does not need to know that the model is a random forest, or that it is written in Python. They need the menu: where to send the payment, what to include, and what comes back.

### HTTP: request and response

Most APIs talk over **HTTP**, the language of web browsers. A **client** (the one who asks) sends a **request**. A **server** (the one who answers) returns a **response**. Then the exchange is over.

```mermaid
sequenceDiagram
  participant P as Payment system (client)
  participant F as Flask app (server)
  participant M as Model
  P->>F: POST /predict with a payment
  F->>M: three numbers, in the right order
  M-->>F: 1
  F-->>P: 200 and {"is_fraud": 1}
```

A request has four parts:

| Part | Example | Meaning |
|---|---|---|
| Method | `POST` | What kind of action |
| Path | `/predict` | Which service on this server |
| Headers | `Content-Type: application/json` | Facts about the message, like the label on a parcel |
| Body | `{"amount": 3200, ...}` | The content itself |

The two methods you need today:

- **GET** means "give me something". It has no body and changes nothing.
- **POST** means "here is some data, do something with it".

A path and its method together are called an **endpoint**. Our server has two: `GET /health` answers "are you alive?", and `POST /predict` scores a payment.

### Status codes

Each response starts with a three-digit number. The client's program reads it before anything else.

| Range | Meaning | Examples |
|---|---|---|
| 2xx | It worked | `200` OK |
| 4xx | **You**, the client, made a mistake | `400` bad request, `404` no such path, `405` wrong method |
| 5xx | **I**, the server, failed | `500` internal error |

The difference between 4xx and 5xx decides who gets woken at night. If your code has a bug and you return 400, the payment team will search for a mistake that they did not make.

### JSON

The payment system may be written in Java, and our server in Python. They need a shared text format. **JSON** is that format:

```json
{"amount": 3200, "hour": 23, "num_tx_past_day": 5}
```

It looks like a Python dictionary, but it is text. It knows only a few types: text, numbers, `true`/`false`, `null`, lists and objects. Python libraries have many more types, and that difference will cause an error below.

### Flask, and who may knock

**Flask** is a small Python library for building web servers. You write a function, and a line above it says which endpoint it answers.

The server also needs an address and a port. As [Day 2](../../01-foundations/day-02-jupyterlab-config/) explains, `127.0.0.1` accepts connections only from the same computer, and `0.0.0.0` accepts them from the network. The port must be the one that clients were told to use. On the wrong port, the server runs happily and nobody can find it.

## Step by step

### 1. Prepare

Follow [Set up once](../README.md#set-up-once) in the module introduction. Then create a folder for your own version:

```bash
mkdir -p ~/flask-practice && cd ~/flask-practice
source ~/serving-env/bin/activate
```

### 2. Write the smallest possible server

Save this as `app.py`:

```python
from flask import Flask, jsonify

app = Flask(__name__)


@app.get("/health")
def health():
    return jsonify(status="ok")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8085)
```

- `app = Flask(__name__)` creates the web application.
- `@app.get("/health")` is a **decorator**: it tells Flask to call the function below for `GET /health`.
- `jsonify(...)` turns the values into JSON and adds the right `Content-Type` label.
- `if __name__ == "__main__":` runs the server only when you start this file directly, not when a test imports it.

Start it, and leave it running:

```bash
python app.py
```

In a second terminal:

```bash
curl http://localhost:8085/health
```

```text
{"status":"ok"}
```

`curl` is a client for the terminal. You now have a web server.

### 3. Feel what the wrong port is like

Ask for a port where nobody listens:

```bash
curl http://127.0.0.1:8299/health
```

```text
curl: (7) Failed to connect to 127.0.0.1 port 8299 after 0 ms: Couldn't connect to server
```

There is no status code, because no server answered. That is how you tell "I cannot reach it" from "it answered with an error". The colleague's server had this problem, and `port=8085` is the fix.

### 4. Load the model once

Now look at [`solution/app.py`](solution/app.py). Near the top:

```python
model = joblib.load(os.getenv("MODEL_PATH", "model.pkl"))
```

`joblib.load` reads the model from disk. This line is **outside** the functions, so it runs once, when the server starts. If it were inside `predict`, every payment would wait for the file to load.

`os.getenv("MODEL_PATH", "model.pkl")` reads a setting from the environment, with a default. You can use another model without changing the code.

One warning: a `.pkl` file can run code when it is loaded. Only load model files from people you trust.

### 5. Read and check the input

```python
data = request.get_json(silent=True)
if not isinstance(data, dict):
    return jsonify(error="send a JSON object"), 400
```

`request.get_json()` turns the body into a Python dictionary. With `silent=True`, it returns `None` for a broken body instead of raising an error, so we can send our own clear message. The `, 400` sets the status code.

```python
bad = [name for name in FEATURES if type(data.get(name)) not in (int, float)]
if bad:
    return jsonify(error=f"missing or not a number: {', '.join(bad)}"), 400
```

This collects every field that is missing or is not a number, and names them all in the reply. `type(...) not in (int, float)` is strict on purpose: `isinstance(True, int)` is true in Python, so an `isinstance` check would accept `true` as a number.

### 6. Ask the model

```python
prediction = model.predict([[data[name] for name in FEATURES]])[0]
return jsonify(is_fraud=int(prediction))
```

There are three details here:

- **Double brackets.** scikit-learn expects a table: a list of rows. We have one row, so it is a list inside a list. `[0]` takes the first answer out again.
- **Fixed order.** The model was trained on `amount`, `hour`, `num_tx_past_day` and sees only positions. `FEATURES` guarantees that order, whatever order the client used.
- **`int(...)`.** The model returns a NumPy number. JSON does not know that type. Without `int`, you get:

```text
TypeError: Object of type int64 is not JSON serializable
```

### 7. Run it and ask twice

Stop your first server with Ctrl+C. From this lesson's folder in the repository:

```bash
MODEL_PATH=~/serving-practice/models/model.pkl python solution/app.py
```

`NAME=value` before a command sets an environment variable for that command only. In the second terminal:

```bash
curl -X POST http://localhost:8085/predict -H 'Content-Type: application/json' \
  -d '{"amount":3200,"hour":23,"num_tx_past_day":5}'
curl -X POST http://localhost:8085/predict -H 'Content-Type: application/json' \
  -d '{"amount":25.5,"hour":10,"num_tx_past_day":1}'
```

`-X` sets the method, `-H` adds a header and `-d` sends the body.

```text
{"is_fraud":1}
{"is_fraud":0}
```

Always send two very different payments. If both answers match, the API may not be reading your input at all. The [tests](../../tests/test_serving.py) do the same.

### 8. Now make mistakes on purpose

Add `-i` to see the status line and headers, and misspell a field:

```bash
curl -i -X POST http://localhost:8085/predict -H 'Content-Type: application/json' \
  -d '{"amonut":3200,"hour":23,"num_tx_past_day":5}'
```

```text
HTTP/1.1 400 BAD REQUEST
...
{"error":"missing or not a number: amount"}
```

Three more to try:

| What you do | What you get |
|---|---|
| Leave out the `-H` header | `400` and `send a JSON object`, because Flask was not told that the body is JSON |
| Open `/predict` in a browser | `405`, because browsers send GET |
| Ask for `/predictions` | `404`, no such path |

## What went wrong for me

`pip install flask` failed in the lab:

```text
error: externally-managed-environment
× This environment is externally managed
```

Recent Linux versions protect the system's own Python, because parts of the operating system depend on it. The message suggests a flag to override the protection. Do not use it. Create a virtual environment, as you did above. In the lab, Flask was already installed, so I could continue.

My second problem was silent. My lab version filled the gaps:

```python
data.get("amount", 0.0)
```

That looks careful, but read on.

## Break it on purpose

Change the solution so that missing fields become 0, and send the misspelt `amonut` again. The practice model then sees a payment of **0** at 23:00 and answers:

```text
{"is_fraud":0}
```

The real payment was 3,200 and should have been stopped. Instead the client gets status 200 and a confident, wrong answer. No log and no error message points to the mistake. A refused request on the first day is a much better outcome.

## Common mistakes

| Mistake | Result |
|---|---|
| Using `0` for a missing field | Wrong answers with status 200 |
| Loading the model inside the function | Every request is slow |
| Forgetting `int(...)` | `500`, NumPy numbers are not JSON |
| Testing with one payment only | You cannot tell whether the input is used |
| Returning 400 for your own bug | The client searches for a mistake they did not make |

## In real projects

- **Do not use `app.run()` in production.** At start it prints `This is a development server`. It is made for one developer, not for heavy or hostile traffic. A **production server** such as Gunicorn runs the same `app` with several worker processes, and restarts one that crashes. The command is `gunicorn --bind 0.0.0.0:8085 app:app`, which means "in the module `app`, use the object `app`". [Day 66](../day-66-production-stack/) uses it.
- **Do not send raw exception text to callers.** It can reveal file paths and library details. Log it, and return a short message.
- **Return the model version with each answer.** You will need it when someone asks why a payment was blocked.
- **Check ranges too.** This version accepts `"hour": 99`. [Day 58](../day-58-fastapi/) closes that gap.

## Check your understanding

<details>
<summary>1. The client gets "connection refused". Another client gets 500. What is the difference?</summary>

"Connection refused" means that no server answered at that address and port. Check that it is running, and on which port. `500` means the server was reached and its code failed. Read the server's log.
</details>

<details>
<summary>2. Why is a missing field a 400 and not a 500?</summary>

Because the client can fix it by sending a correct request. `500` would say that our server is broken.
</details>

<details>
<summary>3. Why does the client's field order not matter, although the model needs a fixed order?</summary>

JSON fields are found by name. `FEATURES` then builds the row in the training order.
</details>

## Exercises

1. Add `model_version` to the answer, read from an environment variable.
2. Reject an `hour` outside 0 to 23 with a clear message. Count how many lines you need, and compare on Day 58.
3. Install Gunicorn and run the solution with two workers: `cd solution`, then `MODEL_PATH=... gunicorn --bind 0.0.0.0:8085 --workers 2 app:app`.

## Summary

Serving means putting a model behind an address, so that any program can ask it a question. HTTP carries the question, JSON holds the data, and the status code says how it went. Check the input strictly: a clear error is worth more than a confident wrong answer.

**Next:** [Day 58](../day-58-fastapi/) replaces your hand-written checks with one short class.
