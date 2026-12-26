# Day 63: Async Predictions with a Redis-Backed Worker

**Time:** 50 minutes · **Tools:** Flask, Redis

## What you will learn

- What asynchronous inference is, and when you need it
- What Redis, a TTL, a worker and a queue are
- How a client collects an answer that is not ready yet
- What happens to waiting work when the server crashes
- How to read an error message that keeps coming back

## The problem

On [Day 57](../day-57-flask-api/), the client sends a payment and waits for the answer. That is fine while the model needs a few milliseconds.

Now the team wants a heavier model. Each prediction takes seconds. The payment system hangs while it waits. Under load it is worse: all the server's workers are busy, new requests pile up, clients give up and try again, and the retries add even more load.

The new design splits the job in two:

1. The client sends the payment and gets a **ticket number** at once.
2. The model runs in the background, and stores its answer in **Redis**.
3. The client comes back with the ticket and collects the answer.

An app with the endpoints and the background thread exists. Two pieces are missing: saving the result in Redis, and reading it back. Results must be removed automatically after 600 seconds.

## Theory

### Synchronous and asynchronous

**Synchronous** means that the caller waits until the work is done. A phone call is synchronous.

**Asynchronous** means that the caller hands the work over and carries on. A dry cleaner is asynchronous: you leave the coat, get a numbered ticket, and collect the coat later.

```mermaid
sequenceDiagram
  participant C as Client
  participant A as API
  participant W as Background worker
  participant R as Redis
  C->>A: POST /predict-async
  A->>R: result:TICKET = pending
  A->>W: please score this
  A-->>C: 202 and task_id
  W->>R: result:TICKET = done, is_fraud 1
  C->>A: GET /result/TICKET
  A->>R: read result:TICKET
  A-->>C: 200 and is_fraud 1
```

Status `202 Accepted` means exactly this: "I have taken your request, but it is not finished".

Asking again and again until the answer is there is called **polling**. The alternative is a **webhook**: the client gives you an address, and your server calls it when the work is done.

Asynchronous is not faster. The prediction takes just as long, plus some overhead. What improves is that nobody is stuck waiting. If your model answers in 10 milliseconds, stay with Day 57.

### Redis

The worker finishes at one moment, and the client asks at another. The answer needs a place to wait in between.

**Redis** is a database that keeps its data in memory. That makes it very fast. In its simplest use, it is a big dictionary that many programs share: you store a **value** under a **key**, and read it back by the same key.

| Key | Value |
|---|---|
| `result:bbd57fd0...` | `{"status": "done", "is_fraud": 1}` |

Why not a Python dictionary in the server? Because a server usually runs as several processes, and each has its own memory. The process that receives the second request may not be the one that did the work. Redis stands outside, and all of them can reach it.

### TTL: data that cleans up after itself

Some clients never come back for their answer. Without a limit, those answers pile up until the memory is full.

A **TTL** (time to live) solves this. You store a value together with a number of seconds. When the time is up, Redis deletes it. The dry cleaner has the same rule on the wall: coats not collected in 30 days are given away.

### Workers and queues

A **worker** is whatever does the work in the background. Today it is a **thread**: a second line of execution inside the same program. It is easy to start, and it has two weak points.

- **It lives inside the web server.** If the server restarts, the thread is gone, and so is its work.
- **There is no limit.** A thousand requests start a thousand threads, all fighting for the same processor.

Larger systems put a **queue** between the two. A queue is a waiting line that lives outside the web server, often in Redis. The API adds a job to the end. Separate worker programs take jobs from the front, one at a time.

```mermaid
flowchart LR
  A["API"] -->|"add job"| Q[("Queue")]
  Q --> W1["worker 1"]
  Q --> W2["worker 2"]
  W1 --> R[("Results")]
  W2 --> R
```

If traffic doubles, the line gets longer, but nothing breaks. If a worker dies, the job can be given to another one. If the line is always long, add workers.

### Idempotency, in simple words

The client sends a payment, but the network fails before the ticket arrives. The client does not know whether you got it, so it sends it again. Now you have two tasks for one payment.

An operation is **idempotent** if doing it twice has the same effect as doing it once. The button that calls a lift is idempotent: pressing it five times brings one lift. Ordering a coffee is not.

Scoring twice only wastes time. But if the task also blocks a card or sends an email, twice is a real problem. The usual cure is that the **client** sends its own ID with the request, such as the payment number. The server checks if it has already seen that ID.

## Step by step

### 1. Start Redis

With Docker:

```bash
docker run -d --name practice-redis -p 127.0.0.1:6379:6379 redis:7-alpine
```

Without Docker, install it (`sudo apt install redis-server` on Ubuntu or Debian) and run `redis-server`. The address `127.0.0.1` matters: this Redis has no password, so do not open it to the network.

### 2. Play with a key

If you used Docker, put `docker exec practice-redis` in front of each command.

```bash
redis-cli set demo hello ex 2
redis-cli get demo
sleep 3
redis-cli get demo
```

`ex 2` sets the TTL to 2 seconds. The first `get` returns `hello`. The second returns nothing, because the key has expired.

### 3. Connect from Python

Open [`solution/async_app.py`](solution/async_app.py):

```python
store = redis.Redis(host=os.getenv("REDIS_HOST", "localhost"), decode_responses=True)
```

Redis stores bytes. `decode_responses=True` turns them into normal Python text for you.

```python
def save(task_id: str, result: dict) -> None:
    store.set(f"result:{task_id}", json.dumps(result), ex=RESULT_TTL_SECONDS)
```

- `result:` in front of the ID is a habit that keeps different kinds of keys apart.
- `json.dumps` turns the dictionary into text, because Redis cannot store a Python dictionary.
- `ex=600` is the TTL. Value and TTL are set in **one** step, so there is never a key without an end date.

### 4. The background part

```python
def run_prediction(task_id: str, features: list) -> None:
    try:
        prediction = int(model.predict([features])[0])
        save(task_id, {"status": "done", "is_fraud": prediction})
    except Exception:
        app.logger.exception("task %s failed", task_id)
        save(task_id, {"status": "failed"})
```

On Day 58 I warned against `except Exception`. Here it is right, for a special reason. An error in a background thread does not reach the client, because the client already has its 202. If nobody stores "failed", the client waits for an answer that will never come. The full error still goes to the log.

### 5. Accept the request

```python
task_id = uuid.uuid4().hex
save(task_id, {"status": "pending"})  # so an unknown ID can be told apart
threading.Thread(
    target=run_prediction, args=(task_id, features), daemon=True
).start()
return jsonify(task_id=task_id), 202
```

- `uuid.uuid4()` creates a long random ID. A counter (1, 2, 3) would let one client guess another client's ticket.
- `pending` is saved **before** the thread starts. In the other order, a fast worker could write `done`, and we would overwrite it with `pending`.
- `target` is the function to run, and `args` are its arguments.
- `daemon=True` means that the program does not wait for this thread when it exits.

### 6. Hand out the result

```python
stored = store.get(f"result:{task_id}")
if stored is None:
    return jsonify(task_id=task_id, status="unknown or expired"), 404
return jsonify(task_id=task_id, **json.loads(stored))
```

`None` means that Redis has no such key: either the ID was never real, or its 600 seconds are over.

### 7. Try it

From this lesson's folder:

```bash
MODEL_PATH=~/serving-practice/models/model.pkl python solution/async_app.py
```

In a second terminal:

```bash
curl -i -X POST localhost:8085/predict-async -H 'Content-Type: application/json' \
  -d '{"amount":3200,"hour":23,"num_tx_past_day":5}'
```

```text
HTTP/1.1 202 ACCEPTED
...
{"task_id":"bbd57fd0edb0457ab7a5e4dfe374d700"}
```

Copy your own ID and collect the answer:

```bash
curl localhost:8085/result/bbd57fd0edb0457ab7a5e4dfe374d700
redis-cli ttl result:bbd57fd0edb0457ab7a5e4dfe374d700
```

```text
{"is_fraud":1,"status":"done","task_id":"bbd57fd0edb0457ab7a5e4dfe374d700"}
599
```

`ttl` shows the seconds that are left. Now the other two cases:

| Request | Answer |
|---|---|
| `GET /result/nope` | `404`, `unknown or expired` |
| `"hour": "noon"`, then collect | `200`, `"status":"failed"` |

The [tests](../../tests/test_serving.py) check all three with an in-memory copy of Redis.

## What went wrong for me

This lab took me many attempts, and I learnt more from the attempts than from the solution.

The message was always the same: the file `no longer declares _run_prediction(...)`.

**First, I replaced the whole file** instead of finishing the one I had. I pasted in complete code from instructions I followed. It was written without seeing the lab's original. It had a background function too, but called it `background_worker`.

**It worked, and that was misleading.** I replaced the file again, twice, with other complete versions. The message did not change, although my terminal showed this:

```text
"GET /health HTTP/1.1" 200 -
"POST /predict-async HTTP/1.1" 202 -
"GET /result/b5d9a6ca-1410-426b-be9c-f6127755ae0a HTTP/1.1" 200 -
```

Every endpoint answered. How could the file be wrong?

**Then I chased a wrong idea.** I was told that copying from a web page might have added invisible characters. I ran a `sed` command to clean them, first in the wrong folder and then in the right one. It printed nothing, and the message stayed the same.

**The way out was to open the original file.** It had been small and nearly complete all along, with a function called `_run_prediction` and two marked gaps. Two changes were enough:

```python
REDIS.set(RESULT_KEY.format(task_id=task_id), is_fraud, ex=RESULT_TTL_SECONDS)
...
value = REDIS.get(RESULT_KEY.format(task_id=task_id))
```

Here is what I took from it:

1. **Read the message word by word.** "No longer declares" says that something *used to be there* and is gone. That was the full answer, from the first attempt.
2. **Finish the file you were given.** Names are promises. Tests and other programs call your functions by name. Replace a file, and you break promises that you never saw.
3. **"It works" is not "it is what was asked".** My version answered requests correctly, and still broke the agreement.
4. **If the same error comes back twice, stop changing the code.** The next change is a guess too. Compare with the original instead. If the file is in Git, `git diff` shows the missing function in a second.

The file in `solution/` is my own later version. It covers the failures described next.

## Break it on purpose

The lab's version stored a result only on success. So a task that failed answered "pending" for ever, and so did an ID that never existed. The client cannot tell "wait a little" from "this will never come". That is why the solution stores `pending`, `done` or `failed`, and returns 404 for the rest.

One hole remains. Make the model slow by adding `import time` and, as the first line inside `try`, `time.sleep(3)`. Send a request and stop the server (Ctrl+C) before the three seconds are over. Start it again and ask for the result:

```text
{"status":"pending","task_id":"0832f21235ac44bea65b4a934d6e592c"}
```

The task is lost, but Redis still says `pending`, and will do so until the TTL ends. Redis survived the crash. The thread did not. This is the reason for real queues.

## Common mistakes

| Mistake | Result |
|---|---|
| No TTL | Memory fills up with answers nobody collects |
| Results in a Python dictionary | Works with one process, fails with several |
| Not storing failures | The client waits for ever |
| Returning 200 instead of 202 | The client may think the work is done |

## In real projects

- **Use a real queue** such as Celery or RQ, with separate worker programs. Restarting the web server then loses no work.
- **Limit the number of tasks that run at once.** One new thread per request can overload the machine.
- **Handle repeats.** Redis can claim an ID only if it is new: `SET key value NX EX 600`. `NX` means "only if it does not exist". The first caller gets `OK`, and the second gets nothing.
- **Decide what happens without Redis.** I stopped Redis and sent a request: the app answered `500`. That is honest, but plan for it.

## Check your understanding

<details>
<summary>1. The API returns 202. Does that mean the payment is not fraud?</summary>

No. It only means that the request was accepted. The prediction may not have started.
</details>

<details>
<summary>2. Why does the result need to be in Redis, and not in a variable?</summary>

The web server may run as several processes, and each has its own memory. The one that answers the second request may not have the result.
</details>

<details>
<summary>3. A result has a TTL of 600 seconds. The client asks after 15 minutes. What does it get?</summary>

`404` with `unknown or expired`. The client must send the payment again.
</details>

## Exercises

1. Write a small client that sends a payment and polls every half second, but gives up after 10 seconds.
2. Validate the input **before** you return 202, as on Day 57. Why is that better than a failed task?
3. Accept a `payment_id` and use `store.set(key, task_id, nx=True, ex=600)` so that the same payment is scored only once. Return the first task's ID for a repeat.

## Summary

Asynchronous serving gives the client a ticket at once and the answer later. Redis holds the answer in between, and a TTL cleans up. Always store failures too. And when an error message keeps returning, read it word by word before you change anything.

**Next:** [Day 64](../day-64-api-gateway/) puts several models behind one address.
