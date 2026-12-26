# Day 63: Async Predictions with a Redis-Backed Worker

**Symptom:** the lab says the file "no longer declares `_run_prediction(...)`"
**Root cause:** I replaced the file instead of finishing it.
**Tools:** Flask, Redis

## Problem

A request should get a task ID at once. The model runs in the background and stores the answer in Redis, where the client collects it.

```mermaid
sequenceDiagram
  Client->>API: POST /predict-async
  API-->>Client: task_id (202)
  API->>Redis: result, kept for 600 seconds
  Client->>API: GET /result/task_id
  API->>Redis: read
  API-->>Client: is_fraud
```

## What went wrong on the way

This one took many attempts. My version **worked**: the log shows 200 and 202 replies. The lab still rejected it with the same message each time.

I was pasting complete new files, written without seeing the original. They used a different function name, and the lab checked for `_run_prediction`. Once I started from the original file, only two small changes were needed:

```python
REDIS.set(RESULT_KEY.format(task_id=task_id), is_fraud, ex=RESULT_TTL_SECONDS)
...
value = REDIS.get(RESULT_KEY.format(task_id=task_id))
```

## Fix

[`solution/async_app.py`](solution/async_app.py) is my own version, and also covers the failures listed below.

## Verify

The [tests](../../tests/test_serving.py) check a finished task, a failed task and an unknown ID, using an in-memory copy of Redis.

## Lesson

"No longer declares" was the answer all along: something that used to be there had gone. When the same error keeps returning, stop changing the code and read the message word by word. Then compare your file with the original.

## Production notes

*Added afterwards; not part of the lab.*

- **In the lab version, a failed task says "pending" for ever**, and so does an ID that never existed. The solution stores `pending`, `done` or `failed`, and returns 404 for unknown IDs.
- **A restart loses running tasks**, because the threads live inside the web server. Use a real queue such as Celery or RQ, with separate workers.
- Limit how many tasks can run at once. A new thread for every request can overload the machine.
