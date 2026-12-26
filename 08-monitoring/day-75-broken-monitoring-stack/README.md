# Day 75: Fix and Complete an End-to-End Monitoring Stack: Prometheus, Grafana, Evidently

**Time:** 75 minutes · **Tools:** Docker Compose, Prometheus, Grafana, curl

## What you will learn

- How to debug a chain of services without guessing
- Why several faults together look like one big one
- How to read three different kinds of connection error
- Why a corrected file may still have no effect
- How to finish a dashboard so that others can find it

## The problem

A colleague has built the monitoring stack for the fraud model and gone on holiday. All containers are running, and none has crashed. But:

- the emitter's `/metrics` page returns **404**
- Prometheus says the emitter is **DOWN**
- every Grafana panel is **empty**

There are three faults, each in a different configuration file. The Python code is correct.

You are done when the page answers 200, Prometheus shows the target as UP, Grafana shows data, and there is a dashboard with at least three panels and a tag, so that the operations team can find it.

## Theory

### A chain of links

A number on a chart has travelled through several places:

```mermaid
flowchart LR
  E["1. Emitter<br/>publishes /metrics"] --> P["2. Prometheus<br/>collects and stores"]
  P --> D["3. Data source<br/>Grafana's address for Prometheus"]
  D --> G["4. Panel<br/>sends a query"]
```

If **any** link is broken, the result at the end is the same: an empty panel. The panel tells you that something is wrong, but not where.

It is like a light that does not come on. The bulb, the switch, the fuse or the power station could be the cause. Changing the bulb three times does not help if the fuse is out.

### Start at the source

Begin at link 1, prove that it works, and then go to the next. Do not go on until the current link is proven. This has two advantages:

- When a check fails, the fault is in **this** link, because everything before it works.
- With several faults, you meet them one at a time.

Many people start at the end, because that is where they see the problem. They change the query, then the panel, then the time range, and none of it can help while Prometheus is empty.

For a long chain you can also test the middle first and then continue in the broken half. Here, four links are few enough to go in order.

### One fault can hide another

If you repair one of three faults, the panel is **still empty**. It is easy to conclude that your repair was wrong and undo it. Judge each repair by the check for that link, never by the final chart.

The error message is a better guide. When a message *changes*, you have made progress, even if it is still an error.

### Three errors, three meanings

| Message | What happened | Where to look |
|---|---|---|
| `connection refused` | The machine answered, but nothing listens on that port | Port number, or the program is not running |
| `no such host` | The name could not be found | Spelling of the service name, or a different network |
| `404 Not Found` | A program answered, but it does not know this page | Path, or **the wrong program** is running there |

These say more than "it does not work". A 404 is almost good news: address and port are fine, and somebody is talking to you.

### Files are read at the start

Prometheus and Grafana read these configuration files when they start. If you edit a file while the service runs, nothing changes until it is reloaded.

Docker Compose adds a trap. `docker compose up -d` recreates a container only if its **definition** changed, meaning the Compose file, its variables or its image. If you edit `prometheus.yml`, the definition is the same, so Compose reports the container as running and leaves it alone.

| You changed | Command |
|---|---|
| `docker-compose.yml` | `docker compose up -d` |
| `prometheus.yml` | `docker compose restart prometheus` |
| A Grafana provisioning file | `docker compose restart grafana` |
| Python code in the image | `docker compose up -d --build` |

## Step by step

### 1. Create the broken stack

My lab files are gone, so I wrote a small script that puts three similar faults into a **copy** of the stack. Try not to read it yet.

```bash
cd /path/to/100-days-of-mlops/08-monitoring
cp -r stack ~/monitoring-broken
sh day-75-broken-monitoring-stack/start/break.sh ~/monitoring-broken
cd ~/monitoring-broken
export GRAFANA_PASSWORD=choose-one
docker compose up -d --build
```

Stop any other copy first, because the ports are the same. Now try to repair it yourself, and read on when you are stuck.

### 2. See what is running

```bash
docker compose ps
```

Every service is **running**. That means only that the main program of each container has not ended. It says nothing about whether it does its job.

### 3. Link 1: the emitter

```bash
curl -i localhost:5000/metrics
```

`-i` also shows the first lines of the answer:

```text
HTTP/1.0 404 File not found
Server: SimpleHTTP/0.6 Python/...
```

Something answers, so address and port work. But look at the second line. Our emitter is a Flask program. `SimpleHTTP` is Python's small built-in **file** server. The wrong program is running.

Which command does the container run? In [the correct `docker-compose.yml`](../stack/docker-compose.yml), the `metric-emitter` service has no `command`, so it uses the one from the image. In the broken copy there is an extra line:

```yaml
    command: ["python3", "-m", "http.server", "5000"]
```

Delete it. The Compose file has changed, so `up` is enough:

```bash
docker compose up -d
curl -s localhost:5000/metrics | grep prediction_accuracy
```

You should see a value. Link 1 is proven. The panels are still empty, and that is expected.

### 4. Link 2: Prometheus

```bash
curl -s localhost:9090/api/v1/targets | python3 -c '
import json, sys
for t in json.load(sys.stdin)["data"]["activeTargets"]:
    print(t["health"], t["scrapeUrl"], t["lastError"])'
```

This prints the three useful fields for each target. Expect `down`, the address that Prometheus visits, and an error that ends in `connection refused`. The page `http://localhost:9090/targets` shows the same.

The address ends in `:8000`. You have just used port 5000 successfully, so 8000 is wrong. Correct it in `prometheus.yml`:

```yaml
      - targets:
          - metric-emitter:5000
```

```bash
docker compose restart prometheus
```

Run the check again after ten seconds. It must say `up`. Then prove that data is stored:

```bash
curl -s 'localhost:9090/api/v1/query?query=prediction_accuracy'
```

An empty `"result":[]` means no data yet.

### 5. Link 3: Grafana's data source

```bash
curl -s -u "admin:$GRAFANA_PASSWORD" localhost:3000/api/datasources/uid/prometheus/health
```

It does not say OK. Look at the address that Grafana uses, in `grafana/datasources/prometheus.yml`:

```yaml
url: http://prometheus:9091
```

Prometheus listens on **9090**. Correct it, restart Grafana, wait a few seconds and repeat the check:

```bash
docker compose restart grafana
```

Now it should contain `"status":"OK"`.

### 6. Link 4: the panels

Open **Day 71: Model overview** in Grafana. The panels fill with data. Panels that use `rate()` need a minute, because they need at least two readings.

If a panel is still empty now, you know that the fault is in the panel: its query, its time range or its data source.

### 7. Finish the dashboard

In the lab I also had to build an overview with three or more panels and a tag. You know every part of it from [Day 71](../day-71-model-overview/): request rate, p95 latency and accuracy. In the dashboard's settings, add the tags `mlops` and `monitoring`, and save.

A **tag** is a keyword for the search on the Dashboards page. The files in the stack have them too:

```json
"tags": ["mlops", "monitoring"]
```

A dashboard that nobody can find does not help at 3 a.m.

### 8. Test the last mile

An empty panel should never surprise you again, so test the alarm as well:

```bash
docker compose stop metric-emitter
```

After a minute or two, the rule from [Day 70](../day-70-quality-gates/) has no data. Because `noDataState` is `Alerting`, it should fire, and the message should appear at `http://localhost:5001`. Start the emitter again afterwards.

## What I know about the lab's faults

My log contains the three symptoms and the task, but it does **not** record the exact wrong values. It also ends before my final check, so I will not pretend to remember them.

KodeKloud has published its [own solutions](https://github.com/kodekloudhub/100-days-of-mlops-solutions), and they name two of the three:

- Prometheus visited port **8000** instead of 5000
- Grafana's data source used port **9091** instead of 9090

The third made `/metrics` return 404. In my practice version, I produce that 404 by starting the wrong program. The lab may have done it in another way.

The Evidently program in the lab was healthy. It calculated drift scores correctly all the time, and nobody could see them. A correct calculation is worthless if the chain behind it is broken.

## Break it on purpose

Create the broken copy again, but repair the links in the **opposite** order: Grafana first, then Prometheus, then the emitter. After each repair, write down what the panels show and what the error at `localhost:9090/targets` says. After the second repair, the error should change from `connection refused` to a 404. That change is your proof of progress.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Starting with the panel | You change things that were right | Start at the source |
| Changing three things at once | You do not know what helped | One change, one check |
| Undoing a repair because the panel is still empty | You put a fault back | Judge each link by its own check |
| Editing a file without a restart | The old settings stay active | Restart that service |
| Reading "running" as "working" | You skip the broken container | Ask the service a real question |

## In real projects

- **Automate the four checks.** A script that tests each link after every change finds these faults in seconds. This project's tests do that: they start the stack, ask Grafana for its health and run each panel's query.
- **Write each port in as few places as possible.** Two of these faults were a number that did not agree with another file.
- **Validate files before you use them.** Prometheus comes with `promtool check config`. It finds spelling mistakes in the format, but it cannot know that a port is wrong.
- **Alert on `up == 0`**, so that a broken link announces itself.
- **Write down the faults you find**, while you still remember them. I did not, and this lesson has a gap because of it.

## Check your understanding

<details>
<summary>1. Prometheus reports <code>no such host</code> for the target. Would a different port help?</summary>

No. The name was not found, so no port was ever tried. Check the spelling of the service name and whether both containers share a network.
</details>

<details>
<summary>2. You corrected <code>prometheus.yml</code> and ran <code>docker compose up -d</code>, but the target is still DOWN. Why?</summary>

The definition of the container did not change, so Compose did not recreate it. Prometheus is still using the settings it read at the start. Restart it.
</details>

<details>
<summary>3. All the containers were running the whole time. What does that tell you?</summary>

Only that no main program had ended. A wrong port or address does not crash anything, which is why such faults stay silent.
</details>

## Exercises

1. Write a script that checks links 1 to 3 in order and stops at the first broken one with a clear message.
2. Ask a friend to put one fault into your stack. Find it and note how many minutes and how many checks you needed.
3. Change the service name in `prometheus.yml` to `metric-emiter`. Compare the error with the one for a wrong port.

## Summary

An empty panel can have its cause anywhere in the chain. Start at the source, prove each link before the next, and let the exact error message guide you. After editing a file, make sure that the service has read it. "Running" does not mean "working".

This was the last day of the monitoring module. You can now measure a model, see its problems, tell the right person, and decide safely about a replacement.

**Next:** [Day 76](../../09-ci-cd/day-76-lint-and-test/) begins the CI/CD module, where checks run by themselves on every change.
