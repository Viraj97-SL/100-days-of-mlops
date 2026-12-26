# Day 66: Production Model Serving with Docker Compose

**Time:** 60 minutes · **Tools:** Flask, Gunicorn, Redis, nginx, Prometheus, Grafana, Docker Compose

## What you will learn

- How the parts of a serving system work together
- What rate limiting is, and how a shared counter does it
- What metrics are, and how Prometheus and Grafana use them
- How to find a fault by following a request hop by hop

## The problem

The fraud API is going live. Around it, the team has built a complete system: a gateway in front, a limit on how often each client may call, and dashboards to see how busy it is. That makes five programs in five containers.

You start everything, and every container says "running". Then the first check fails:

```text
nginx /predict did not return JSON
```

The dashboards are empty as well. No container has crashed. Nothing in the message says which of the five is to blame.

You are finished when:

1. a payment sent to the gateway on port **8085** returns a prediction
2. Prometheus reports that it can read the API's numbers
3. a Grafana dashboard shows the number of requests per second

## Theory

### The five parts

| Part | Its job | Where you met it |
|---|---|---|
| **Model API** (Flask on Gunicorn) | Answers the question | [Day 57](../day-57-flask-api/) |
| **nginx** | The only door for clients | [Day 64](../day-64-api-gateway/) |
| **Redis** | Counts requests per client | [Day 63](../day-63-async-redis/) |
| **Prometheus** | Collects numbers about the system | new |
| **Grafana** | Draws the numbers as charts | new |

```mermaid
flowchart LR
  C["client"] -->|":8085"| N["nginx :80"] -->|":5000"| A["model API"] --> R["Redis :6379"]
  P["Prometheus :9090"] -->|"GET /metrics"| A
  G["Grafana :3000"] -->|"asks for data"| P
```

Follow the arrows. There are two separate journeys: **clients** come in through nginx, and **Prometheus** goes to the API directly. If both fail, look at what they share.

### Development server and production server

Flask's built-in server is meant for one developer. **Gunicorn** is a production server for Python web apps. It starts one or more **worker** processes, each with a copy of the app, and replaces a worker that dies. With `--threads 4`, one worker can handle four requests at the same time. Your Flask code does not change.

### Rate limiting

A **rate limit** is a maximum number of requests per client and period. Ours is 1,000 per minute. It protects the service from a program stuck in a loop, from abuse, and from one client using up everything.

It needs a counter for each client. The counter cannot live in the API's memory, because several workers would each count separately. So it lives in Redis, with a TTL of 60 seconds:

1. A request arrives from address `203.0.113.7`.
2. Add 1 to the key `rate:203.0.113.7`.
3. If the key is new, set it to expire in 60 seconds.
4. If the number is above the limit, answer `429 Too Many Requests`.

After a minute, Redis deletes the key and the client starts again at zero.

### Who is the client?

Behind a gateway, the API sees every request coming from nginx. All clients would share one counter. So nginx writes the real address into a header, `X-Real-IP`, and the API reads it.

But a header is only text, and anyone can write one. It can be trusted only if **every** request comes through nginx, which overwrites it. That is why the API must not be reachable from outside.

### Metrics

A **metric** is a number that describes a running system, such as how many requests it has answered. The API offers its metrics as plain text at `/metrics`:

```text
flask_http_request_total{method="POST",status="200"} 5.0
flask_http_request_total{method="POST",status="429"} 2.0
```

The part in curly brackets holds **labels**. They split one metric into groups.

**Prometheus** visits this page every few seconds and stores the numbers with the time. A visit is called a **scrape**, and each place it visits is a **target**. If a target does not answer, Prometheus marks it as **down**.

`flask_http_request_total` is a **counter**: it only goes up. "52,340 requests since the start" is not very useful. What you want is the speed. PromQL, the query language of Prometheus, has a function for that:

```text
rate(flask_http_request_total[1m])
```

This means "how fast did it grow per second, over the last minute?". If the counter went from 100 to 160 in 60 seconds, the rate is 1 request per second.

**Grafana** does not collect anything. It sends such queries to Prometheus and draws the answers.

### Why "not JSON" is a clue

Our API always answers in JSON when it works. nginx answers in **HTML** when it cannot reach the API. So "not JSON" says something about *who* answered: probably not the model, but the program in front of it.

## Step by step

You need Docker. All files are in [`solution/`](solution/). My lab notes end before the last successful check, so this folder is my own rebuild. The [tests](../../tests/test_docker.py) start the whole stack and check the three goals from "The problem".

### 1. Read the API

In [`solution/app/app.py`](solution/app/app.py), one line adds the metrics page:

```python
PrometheusMetrics(app)
```

This library counts every request and publishes `/metrics`. The rate limit is this function:

```python
def too_many_requests(client: str) -> bool:
    key = f"rate:{client}"
    count, _ = store.pipeline().incr(key).expire(key, WINDOW_SECONDS, nx=True).execute()
    return count > LIMIT
```

- `incr` adds 1, and creates the key if it does not exist.
- `expire(..., nx=True)` sets the TTL only if the key has none. Otherwise, each request would push the end further away.
- `pipeline()` sends both commands as **one step**. If they were separate and the app crashed between them, the key would never expire, and that client would be blocked for good.

### 2. Bring in the faults

Copy the solution and put the lab's two mistakes back:

```bash
cp -r solution ~/stack-practice && cd ~/stack-practice
sed -i 's/model-api:5000/model-api:8000/' nginx.conf prometheus.yml
```

`sed -i 's/old/new/'` replaces text inside files. (On macOS, write `sed -i ''`.) Now start:

```bash
export GRAFANA_PASSWORD=choose-one
docker compose up -d --build
docker compose ps
```

The password is not in the file. `${GRAFANA_PASSWORD:?...}` in the Compose file makes Docker stop with a message if you forget to set it.

Everything is "running". That only means that the programs started.

### 3. See the fault

```bash
curl -i -X POST localhost:8085/predict -H 'Content-Type: application/json' \
  -d '{"amount":3200,"hour":23,"num_tx_past_day":5}'
```

```text
HTTP/1.1 502 Bad Gateway
Content-Type: text/html
...
<center><h1>502 Bad Gateway</h1></center>
```

This is the "not JSON" answer. **502** means "I am the gateway, and I could not get an answer from the server behind me".

### 4. Follow the request hop by hop

Do not guess. Check each hop, starting at the end furthest from the client.

**Hop 1: is the API itself fine?** Ask from inside its container, where nothing stands in between:

```bash
docker compose exec model-api python3 -c \
  "import urllib.request as u; print(u.urlopen('http://localhost:5000/health').read())"
```

A normal answer means that the app works, on port **5000**.

**Hop 2: what does nginx try to do?** Read its log:

```bash
docker compose logs nginx
```

When I ran the same fault without containers, nginx wrote:

```text
connect() failed (111: Connection refused) while connecting to upstream, ... upstream: "http://127.0.0.1:8299/predict"
```

In your stack, the address ends in `:8000`. There it is: nginx knocks on 8000, and the app listens on 5000.

**Hop 3: what does Prometheus see?** Open `http://localhost:9090/targets`. The target `model-api` is **down**, with `connection refused` for the same wrong port.

There was one cause, and it was written down in two files.

### 5. Fix both files

```diff
-server model-api:8000;
+server model-api:5000;
```

```bash
sed -i 's/model-api:8000/model-api:5000/' nginx.conf prometheus.yml
docker compose up -d --force-recreate nginx prometheus
```

`--force-recreate` is needed because both programs read their files only at startup, and Compose does not notice a change inside a mounted file.

Repeat the request from step 3. You should get `{"is_fraud":1}`. On the targets page, `model-api` changes to **up**.

### 6. Look at the dashboard

Create some traffic:

```bash
for i in $(seq 100); do
  curl -s -o /dev/null -X POST localhost:8085/predict -H 'Content-Type: application/json' \
    -d '{"amount":3200,"hour":23,"num_tx_past_day":5}'
  sleep 0.2
done
```

Open `http://localhost:3000`, log in as `admin` with your password, and find the dashboard **Model API**. The line rises while the loop runs. Its query is:

```text
sum by (status) (rate(flask_http_request_total[1m]))
```

`sum by (status)` adds up everything with the same status code, so you see one line for successes and one for each kind of error.

You did not have to build this dashboard by hand. It is a file, [`request-rate.json`](solution/grafana/dashboards/request-rate.json), which Grafana loads at startup. This is called **provisioning**. If the container is deleted, the dashboard comes back.

### 7. Test the limit

Under `environment` of `model-api` in `docker-compose.yml`, add `RATE_LIMIT: "5"`, then run `docker compose up -d`. Send seven payments quickly. With the same setting and no containers, I got:

```text
{"is_fraud":1} 200
{"is_fraud":1} 200
{"is_fraud":1} 200
{"is_fraud":1} 200
{"is_fraud":1} 200
{"error":"too many requests"} 429
{"error":"too many requests"} 429
```

## What went wrong for me

My notes show both configuration files pointing to port 8000. Later, the check failed with "did not return JSON". I cannot tell you if the corrected files had been loaded by then, because I did not check. I did not look at the raw answer from nginx or at its log either.

I had been given a list of possible causes: the metrics, the Redis address, the model path, the ports. Instead of testing them one by one, I threw everything away and started again from the beginning. That can work, but it teaches nothing, and in production you cannot do it.

Step 4 is what I should have done. Each hop gives a yes or a no, and after three questions you know the cause.

## Break it on purpose

The rate limit trusts a header. Can you cheat? I tried both ways, after my address had reached the limit, with a made-up `X-Real-IP`:

| Request | Result |
|---|---|
| Straight to the API, `X-Real-IP: 1.2.3.4` | `200`, the limit is avoided |
| Through nginx, with another made-up address | `429`, nginx replaced the header |

In the Compose file, the API therefore has `expose` and not `ports`. `ports` opens a door to the outside. `expose` is only a note for the reader. The lab published port 5000, which left the side door open.

## Common mistakes

| Mistake | Result |
|---|---|
| Believing "running" means "working" | The fault is found by the first customer |
| Using `localhost` for another container | Inside a container, `localhost` is that container itself |
| Changing a mounted file without a restart | The old settings stay active |
| Publishing the API's port | Clients can go around the gateway and its limits |
| Showing `/metrics` to the public | Strangers can read how your system is doing |

## In real projects

I changed four things compared with the lab:

- **The API is not published**, for the reason above.
- **Counting and expiry are one step**, so no client can be blocked for ever.
- **`/metrics` is hidden from the public.** nginx answers 404 for it. Prometheus reads it on the private network. Gunicorn also replaces the development server.
- **The dashboard is a file**, so it survives a rebuild.

Some work is still open before real use:

- **HTTPS**, so nobody can read the payments on their way.
- **Exact image versions everywhere.** Prometheus and Grafana have a full version number in the Compose file. `nginx:alpine` and `redis:7-alpine` do not, so the same file may start a different nginx next month.
- **A decision about Redis.** I stopped Redis while the rest was running, and every prediction failed with `500`, although the model was fine. Should the API answer without a limit in that case, or refuse? Both are defensible, but choose before it happens.

## Check your understanding

<details>
<summary>1. The API works, but <code>/predict</code> through nginx returns 502. What do you check first?</summary>

The nginx log, which names the address it tried. Compare the host and port with the ones the app really uses.
</details>

<details>
<summary>2. A prediction works through nginx, but the Grafana chart is empty. Which parts can you rule out?</summary>

nginx, the model and Redis: the first journey works. Look at the second one. Is the target up in Prometheus? If it is, check Grafana's data source and the query.
</details>

<details>
<summary>3. Why use <code>rate(...)</code> and not the counter itself?</summary>

A counter only rises, and it starts at zero again when the app restarts. The rate shows how busy the system is now, and it copes with restarts.
</details>

## Exercises

1. Stop Redis with `docker compose stop redis` and send a payment. Then change the API to answer without a limit when Redis is unreachable, and write a line to the log.
2. Add a panel that shows only the share of requests with status 429.
3. Break one more thing, such as the data source address in Grafana. Ask a friend to find it with the hop-by-hop method.

## Clean up

```bash
docker compose down -v
```

This removes the containers, the network and the volumes.

## Summary

A production service is more than a model: a gateway, limits, metrics and dashboards surround it. When something fails, do not guess. Follow the request one hop at a time, and notice who is answering, because an HTML page from nginx says that the model was never asked.

**Next:** [Day 67](../../08-monitoring/day-67-grafana-data-source/) begins Module 8, where you watch the model itself.
