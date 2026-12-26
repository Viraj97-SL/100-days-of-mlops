# Day 64: Serve Multiple Models Behind Unified API Gateway

**Time:** 45 minutes · **Tools:** nginx, Docker Compose

## What you will learn

- What a reverse proxy and an API gateway are
- How containers find each other by name
- How nginx chooses a destination and rewrites the path
- What the slash at the end of `proxy_pass` does
- How to tell which program sent a 404

## The problem

The company now has three models: **fraud**, **churn** (will this customer leave?) and **recommend** (what might they buy?). Each runs in its own container.

If each had its own port, every client would need a list: 8085 for fraud, 8086 for churn, 8087 for recommendations. Move one, and all the lists are wrong. Every model would also need its own login, its own limits and its own certificate.

The team wants **one address**. All requests go to port 8085, and the path decides which model answers:

| Request | Goes to |
|---|---|
| `POST :8085/fraud/predict` | the fraud model |
| `POST :8085/churn/predict` | the churn model |
| `POST :8085/recommend/predict` | the recommendation model |

Fraud and churn already work. The recommendation service is written, but nobody has connected it. Your job is to add it, without breaking the other two.

## Theory

### A reverse proxy

A **proxy** is a program that passes requests on for somebody else. A **reverse proxy** stands in front of servers. Clients talk only to it. It passes each request to the right server, and brings the answer back.

A hotel reception works like this. You call one number and say "housekeeping, please". You do not know which room housekeeping sits in, and if they move tomorrow, your number stays the same.

**nginx** (say "engine-x") is a very common reverse proxy. When a reverse proxy also handles shared concerns for a group of APIs, such as login and limits, people call it an **API gateway**.

```mermaid
flowchart LR
  C["client"] -->|":8085"| N["nginx"]
  N -->|"/fraud/"| F["fraud:5000"]
  N -->|"/churn/"| H["churn:5000"]
  N -->|"/recommend/"| R["recommend:5000"]
```

### How containers find each other

**Docker Compose** starts several containers from one file ([Day 52](../../06-docker/day-52-compose-dev-stack/)). It also gives them a private network, where each service's name works as an address. nginx can call `http://recommend:5000`, because the service is called `recommend`.

All three apps use port 5000. That is no conflict: each container has its own address. Only nginx has a `ports` entry, so only nginx can be reached from outside.

### upstream and location

An nginx configuration for this job has two building blocks.

An **upstream** gives a name to a destination:

```nginx
upstream recommend_backend {
    server recommend:5000;
}
```

A **location** is a rule: "if the path starts with this, do that".

```nginx
location /recommend/ {
    proxy_pass http://recommend_backend/;
}
```

The upstream is an entry in the phone book. The location is the decision to call. You need both. An entry that nobody calls does nothing, and it is **not an error**.

### The slash at the end

Look closely at `http://recommend_backend/`. The last character changes everything.

The apps know only one path, `/predict`. They have never heard of `/recommend/predict`. Someone has to remove the first part. That is called **path rewriting**, and nginx does it according to one rule:

- **There is a path after the server name** (a single `/` counts): nginx replaces the part that matched the location with that path.
- **There is none**: nginx passes the path on unchanged.

| Configuration | Client asks for | App receives | Result |
|---|---|---|---|
| `proxy_pass http://recommend_backend/;` | `/recommend/predict` | `/predict` | 200 |
| `proxy_pass http://recommend_backend;` | `/recommend/predict` | `/recommend/predict` | 404 |

### Who sent that 404?

With a gateway in between, an error can come from two programs. That confuses many people, so learn to see the difference. Look at the page itself:

| Text in the page | Who sent it | What it means |
|---|---|---|
| `404 Not Found` and `nginx/1.x` | nginx | No location matches. The request never left the gateway |
| `The requested URL was not found on the server` | Flask | The request arrived, with the wrong path |

A `502 Bad Gateway` from nginx is the third case: a location matched, but the app behind it did not answer.

## Step by step

You need Docker. The full set of files is in [`solution/`](solution/). The lab had three separate apps. Here, one small app plays all three, and an environment variable tells it which one it is.

### 1. Read the app

[`solution/service/app.py`](solution/service/app.py) has a single endpoint:

```python
@app.post("/predict")
def predict():
    return jsonify(service=os.environ["SERVICE_NAME"])
```

It does not contain a model. It only says its name, which is exactly what you need to test a gateway.

### 2. Make a copy without the third service

```bash
cp -r solution ~/gateway-practice && cd ~/gateway-practice
```

To start where the lab started, remove four pieces: the `recommend` service in `docker-compose.yml`, `recommend` under `depends_on`, and in `nginx.conf` the `recommend_backend` upstream and the `/recommend/` location. Then:

```bash
docker compose up -d --build
curl -X POST localhost:8085/fraud/predict
curl -X POST localhost:8085/recommend/predict
```

`-d` runs the containers in the background, and `--build` builds the images first. Fraud answers. The second request gets a 404 page.

### 3. Put the four pieces back

Adding a service takes **four** changes in two files.

**Change 1.** The service, in `docker-compose.yml`:

```yaml
  recommend:
    <<: *service
    container_name: mm-recommend
    environment:
      SERVICE_NAME: recommend
```

`<<: *service` is a YAML shortcut. It copies the settings marked `&service` at the top of the file, so you do not repeat them.

**Change 2.** Its name under nginx's `depends_on`:

```yaml
    depends_on:
      - fraud
      - churn
      - recommend
```

This tells Compose to start the apps before nginx. It matters, because nginx looks up all names when it starts. If one is unknown, it refuses to run. I tested this configuration outside the Compose network, and got:

```text
nginx: [emerg] host not found in upstream "fraud:5000"
```

**Change 3.** The `upstream` block in `nginx.conf`.

**Change 4.** The `location` block, with its final slash. Copy both from the theory section.

### 4. Apply and test all three

```bash
docker compose up -d --build
docker compose restart nginx
for name in fraud churn recommend; do
  curl -X POST localhost:8085/$name/predict
done
```

```text
{"service":"fraud"}
{"service":"churn"}
{"service":"recommend"}
```

The `restart` is needed because nginx reads its file only at startup. Compose sees that the file is still mounted in the same place, and does not notice that the text inside has changed.

Test **all** services after such a change, not only the new one. The gateway is shared, so a mistake for one can hurt the others. The [tests](../../tests/test_docker.py) start the four containers and call each model through port 8085.

## What went wrong for me

I missed two of the four changes. I found out before starting the stack, because I had the files checked first.

In `docker-compose.yml`, `recommend` was missing under `depends_on`. In `nginx.conf`, I had written the new `upstream`, but no `location`. nginx would have started normally and never used it. There would have been no error message, only a 404 for the new path and an upstream that looked perfectly fine in the file.

So treat a new service as a list with four lines, and tick them off.

## Break it on purpose

Remove the last slash from the churn line: `proxy_pass http://churn_backend;`. Run `docker compose restart nginx` and call `/churn/predict`. I ran the same configuration without containers and got a 404 from Flask. The app's log explains it:

```text
"POST /churn/predict HTTP/1.1" 404 -
```

Before the change, the same request was logged as `"POST /predict HTTP/1.1" 200 -`. The log shows what the app **received**, which is the fastest way to find a rewriting problem.

## Common mistakes

| Mistake | Result |
|---|---|
| An upstream without a location | nginx starts normally, and the path gives 404 |
| No final slash in `proxy_pass` | The app gets the full path and answers 404 |
| Editing `nginx.conf` without a restart or reload | The old rules stay active |
| Calling `/fraud` without the final slash | nginx answers `301` and redirects to `/fraud/` |
| Giving every app its own `ports` entry | Clients can go around the gateway |

## In real projects

- **`depends_on` waits for a start, not for readiness.** The container may be running while the app inside is still loading its model. Add a health check ([Day 55](../../06-docker/day-55-healthcheck/)) and `condition: service_healthy`.
- **nginx looks up each address once, at startup.** If a container is recreated and gets a new address, nginx keeps calling the old one. Reload it: `docker compose exec nginx nginx -s reload`.
- **Test the file before you load it:** `docker compose exec nginx nginx -t`. A typing mistake in the gateway takes all models offline.
- **Put shared rules here:** login, rate limits, size limits, timeouts and HTTPS. Then each model does not need its own copy.

## Check your understanding

<details>
<summary>1. All three apps listen on port 5000. Why is there no conflict?</summary>

Each container has its own network address. A port must be unique only within one address.
</details>

<details>
<summary>2. <code>/recommend/predict</code> returns 404, and the page mentions nginx. Where do you look?</summary>

In `nginx.conf`, for a missing or misspelt `location`. The app never saw the request. If the file is right, nginx may not have been restarted.
</details>

<details>
<summary>3. An app knows only <code>/v2/score</code>. Clients should call <code>/loans/score</code>. What is the rule?</summary>

`location /loans/ { proxy_pass http://loans_backend/v2/; }`. The matched part, `/loans/`, is replaced with `/v2/`.
</details>

## Exercises

1. Add a fourth service called `credit`. Write the four changes down first, then make them.
2. Stop one app with `docker compose stop churn`. What does the gateway return for churn? Do the others still work?
3. Read `docker compose logs nginx` and `docker compose logs fraud` for the same request. Which path does each one show?

## Summary

A gateway gives many models one address. nginx picks the destination by path, and the slash at the end of `proxy_pass` decides whether the prefix is removed. A new service needs four changes, and forgetting the last one produces no error.

**Next:** [Day 65](../day-65-canary-rollout/) releases a new model in small steps.
