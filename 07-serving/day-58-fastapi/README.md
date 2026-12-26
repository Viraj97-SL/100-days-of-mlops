# Day 58: Serve an ML Model with FastAPI

**Time:** 40 minutes · **Tools:** FastAPI, Pydantic, Uvicorn

## What you will learn

- What input validation is, and why a model needs it more than most programs
- How to describe valid input once, with a schema
- How FastAPI builds checks and documentation from Python types
- What validation cannot catch

## The problem

The Flask API from [Day 57](../day-57-flask-api/) works. Then someone sends this:

```json
{"amount": -5, "hour": 99, "num_tx_past_day": 5}
```

There is no hour 99. The server answers `{"is_fraud":0}` with status 200. Nobody is told that the question made no sense.

You could write more `if` statements. For three fields, that is fine. For thirty, it becomes a long block of code that nobody wants to touch. And the payment team still has to ask you which fields exist, because nothing documents them.

The team wants a version that:

1. accepts a valid payment and returns 0 or 1
2. **rejects** an impossible one with a clear message, before it reaches the model
3. documents itself, on a page where anyone can try it

The server has a loaded model and a health check, but the description of valid input and the prediction function are missing. You will write both.

## Theory

### Why models need strict input

An ordinary program often crashes on bad input. A model does not. It is a mathematical function: give it any three numbers and it returns an answer, with no sign of doubt. It never says "I have not seen hour 99 in training".

**Validation** means checking data at the door, before you use it. It turns silent nonsense into a visible error.

It helps to separate three levels of checking:

| Level | Question | Example that fails |
|---|---|---|
| Type | Is it the right kind of value? | `"amount": "lots"` |
| Range | Is it possible? | `"hour": 99` |
| Meaning | Does it make sense here? | An amount in yen, for a model trained on dollars |

Today you automate the first two. The third needs a person who knows the business, or monitoring that notices unusual values.

### A schema

A **schema** is a description of what valid data looks like: which fields exist, their types and their allowed values. Compare it with the entry form at a doctor's office. "Date of birth" has boxes for numbers, and the form is refused if it is empty.

Our schema:

| Field | Type | Rule |
|---|---|---|
| `amount` | number | greater than 0 |
| `hour` | whole number | 0 to 23 |
| `num_tx_past_day` | whole number | 0 or more |

### Type hints and Pydantic

Python lets you note the expected type of a value:

```python
hour: int
```

This is a **type hint**. Normally it is only a note. Python itself does not check it.

**Pydantic** is a library that does check. You write a class that describes the data. When someone creates an object from it, Pydantic compares every field with the description, and refuses if something is wrong.

**FastAPI** is a web framework built around this idea. When a function's parameter is a Pydantic class, FastAPI reads the JSON body, checks it, and calls your function only if it is valid.

```mermaid
flowchart LR
  R["Request body (text)"] --> J["Parse JSON"] --> V{"Matches the schema?"}
  V -->|"no"| E["422 and a list of problems"]
  V -->|"yes"| F["Your function, with clean values"] --> O["200 and the answer"]
```

### Status 422

`400` usually means "I cannot make sense of this request". `422` means "I can read it, but its content breaks the rules". FastAPI uses `422` for validation errors. Both are the client's to fix.

### Documentation that cannot go out of date

From the same class, FastAPI creates a description of the whole API in a standard format called **OpenAPI**, at `/openapi.json`. It also serves a web page, at `/docs`, that shows every endpoint and lets you send a request. This page is known as **Swagger UI**.

When you change the class, the page changes with it. A hand-written document would not.

### Uvicorn, the server under it

FastAPI describes *what* to answer. Another program must accept the network connections and pass requests on. For FastAPI, that is **Uvicorn**. The two talk through a standard interface called **ASGI**. (Flask uses an older one, **WSGI**, which is why it runs on Gunicorn.)

## Step by step

### 1. Prepare

Follow [Set up once](../README.md#set-up-once), and activate the environment.

### 2. Describe a valid payment

Open [`solution/app.py`](solution/app.py). This is the heart of it:

```python
class PredictRequest(BaseModel):
    amount: float = Field(gt=0, description="Transaction amount")
    hour: int = Field(ge=0, le=23, description="Hour of the day")
    num_tx_past_day: int = Field(ge=0, description="Transactions in the past day")
```

- `BaseModel` comes from Pydantic. (The name has nothing to do with machine-learning models.)
- `amount: float` sets the type. A field with no default is **required**.
- `gt` means "greater than", `ge` "greater than or equal", `le` "less than or equal".
- `description` appears on the documentation page.

### 3. Describe the answer

```python
class PredictResponse(BaseModel):
    is_fraud: int
```

This tells clients what they will get, and protects you as well. If your code returns something else by mistake, FastAPI refuses to send it.

### 4. Write the prediction

```python
@app.post("/predict")
def predict(tx: PredictRequest) -> PredictResponse:
    row = [[tx.amount, tx.hour, tx.num_tx_past_day]]
    return PredictResponse(is_fraud=int(model.predict(row)[0]))
```

`tx: PredictRequest` does all the work. By the time the function runs, `tx.hour` is a whole number between 0 and 23. There is not one `if` in the function.

Compare it with Day 57: the row is in the training order, and `int(...)` is there for the same reason.

I wrote `def`, not `async def`. FastAPI runs a plain `def` function in a separate thread, so a slow prediction does not stop the server from answering others. Inside `async def`, the same slow line would block everyone.

### 5. Start it

From this lesson's folder:

```bash
MODEL_PATH=~/serving-practice/models/model.pkl \
  uvicorn --app-dir solution app:app --host 0.0.0.0 --port 8085
```

`app:app` means "in the file `app.py`, use the object called `app`". `--app-dir` says where the file is.

### 6. Send good and bad payments

```bash
curl -i -X POST http://localhost:8085/predict -H 'Content-Type: application/json' \
  -d '{"amount":3200,"hour":25,"num_tx_past_day":5}'
```

```text
HTTP/1.1 422 Unprocessable Content
...
{"detail":[{"type":"less_than_equal","loc":["body","hour"],"msg":"Input should be less than or equal to 23","input":25,"ctx":{"le":23}}]}
```

Read the error from left to right. `loc` says **where** (in the body, the field `hour`), `msg` says **what** is wrong, and `input` shows what you sent. A client can fix this without asking you.

| Request | Status |
|---|---|
| Valid payment | 200 |
| `"hour": 25` | 422 |
| A field is missing | 422, one entry for **each** missing field |
| `"hour": 10.5` | 422, "got a number with a fractional part" |
| `"amount": "3200"` (text) | 200, converted to a number |

The [tests](../../tests/test_serving.py) cover the first three. Look at the last row again: Pydantic **converts** a value when the meaning is clear. That is usually convenient, but it is worth knowing.

### 7. Use the documentation page

Open `http://localhost:8085/docs`. Choose **POST /predict**, then **Try it out**, change the numbers and press **Execute**. You can give this link to the payment team. They need nothing else from you.

## What went wrong for me

Two habits from my lab version are worth avoiding. I wrapped the prediction in `except Exception` and returned 400 for everything, so a fault in my own code would have looked like the caller's mistake. I also kept every request in a list in memory. That list never stopped growing, and it is lost at each restart. Use a log or a database.

## Break it on purpose

Send these two. Both return 200:

```bash
curl -X POST http://localhost:8085/predict -H 'Content-Type: application/json' \
  -d '{"amount":3200,"hour":23,"num_tx_past_day":5,"currency":"JPY"}'
curl -X POST http://localhost:8085/predict -H 'Content-Type: application/json' \
  -d '{"amount":true,"hour":23,"num_tx_past_day":5}'
```

In the first, the unknown field `currency` is **ignored**, so the client may believe that the model used it. In the second, `true` became `1.0`, a payment of 1.

Pydantic can be stricter. Add this line inside `PredictRequest`, and both requests are refused:

```python
model_config = {"extra": "forbid", "strict": True}
```

Think before you use `strict`: it also refuses the text `"3200"`.

## Common mistakes

| Mistake | Result |
|---|---|
| Types without ranges | `hour: 99` is a valid `int` |
| `except Exception` around the prediction, returning 400 | Your own bugs are blamed on the caller |
| Giving a field a default "to be safe" | A missing value becomes a silent guess, as on Day 57 |
| `async def` with a slow model call inside | One slow request blocks all others |

## In real projects

- **Use one rule everywhere.** Here, `gt=0` rejects refunds. But on [Day 47](../../05-features-secrets-data-quality/day-47-debug-failing-checkpoint/) I changed the rule for the training data to *allow* negative amounts. The API and the data contract disagree: the model learns from refunds that the API will never let through. Agree on one rule, and use it in both places.
- **Valid is not the same as likely.** An amount of 9,000,000 passes. Validation catches impossible values. Unusual ones need monitoring, which is the subject of Module 8.
- **Changing the schema can break your clients.** Adding a required field makes every old request fail. Offer a new address such as `/v2/predict`, and give people time to move.

## Check your understanding

<details>
<summary>1. A request has <code>hour: 25</code>. Does the model run?</summary>

No. FastAPI checks the body first, returns 422, and never calls your function.
</details>

<details>
<summary>2. Which three jobs does the <code>PredictRequest</code> class do?</summary>

It checks the input, converts the types, and documents the API.
</details>

<details>
<summary>3. Your model has a bug and raises an exception. Should the client get 422?</summary>

No. The request was fine. Let it be a 500, and find the cause in your log.
</details>

## Exercises

1. Add an optional field `currency` that accepts only `EUR`, `USD` or `GBP`. Look up `Literal` in the Pydantic documentation.
2. Start the Day 57 server on another port, and send the same five bad requests to both. Which ones does Flask let through?
3. Open `/openapi.json` and find the rule for `hour`. Which words does it use for 0 and 23?

## Summary

A model answers any question, even an impossible one, so check the input before it gets there. With FastAPI you describe valid data once, in a class. The checks, the type conversion and the documentation all come from that one description.

**Next:** [Day 59](../day-59-batch-predictions/) scores a whole file, and shows how a wrong column order gives wrong answers with no error.
