# Day 74: Add a Custom Business Metric and a Grafana Version Variable

**Time:** 60 minutes · **Tools:** Python, prometheus_client, Prometheus, Grafana

## What you will learn

- Why business numbers belong next to technical ones
- How to add your own metric to a Python program
- Why the place where you create a metric matters
- How to turn a growing total into something readable
- How a dashboard variable lets one chart serve many versions

## The problem

Your dashboard shows requests per second and p95 latency. The head of payments looks at it and asks: "How much fraud is this model finding, **in dollars**? And is version 2 finding more than version 1?"

The dashboard cannot answer. Nobody ever measured it.

You are done when:

- the program publishes the fraud amount in dollars, separately for each model version
- a dashboard charts it
- a menu at the top of the dashboard lets the reader choose version 1, version 2 or both

## Theory

### Technical and business metrics

| Technical metric | Business metric |
|---|---|
| Requests per second | Dollars of fraud found |
| p95 latency | Honest customers blocked by mistake |
| Memory used | Cases waiting for a human check |

A model can be technically healthy and useless for the business. It may catch many tiny frauds and miss the few large ones. Counting frauds would look fine; adding up dollars would show the problem.

Business metrics also give everyone one shared picture. The engineer and the manager look at the same chart and mean the same thing.

### Which type?

We want a running total of dollars. It only grows, so it is a **counter**. A counter does not have to go up by one. It can go up by any positive amount, for example 137.50.

By habit, the name says what it is and in which unit: `fraud_amount_usd_total`. The ending `_total` marks a counter. Without the unit, somebody will one day add cents to dollars.

It gets one label, `version`. Only a few versions exist, so this is safe for [cardinality](../day-69-drift-table/#cardinality-when-labels-go-wrong). An account number would not be.

### Create once, use often

With the Python library `prometheus_client`, a metric has two stages:

1. **Create** it, once, when the program starts. It then registers its name in a list called the **registry**.
2. **Use** it, as often as you like: `FRAUD_AMOUNT.labels("v1").inc(137.50)`.

The page `/metrics` prints everything in the registry. A name may be registered only once. If two objects shared a name, nobody could say which value is right, so the library raises an error.

Think of a scoreboard. You hang it on the wall once, before the match. You do not hang up a new one for every goal.

### A total is not a chart

Drawn as it is, the counter climbs for ever:

- You cannot see whether today was better than yesterday.
- After a restart, it falls to zero, which looks like a catastrophe.

[Day 71](../day-71-model-overview/) showed the cure:

| Query | Meaning |
|---|---|
| `fraud_amount_usd_total` | Dollars since the program started |
| `rate(fraud_amount_usd_total[1m])` | Dollars **per second**, averaged over the last minute |
| `increase(fraud_amount_usd_total[1h])` | Dollars in the last hour |

`increase` is `rate` multiplied by the length of the window. Managers usually prefer it, because few people think in dollars per second.

### Dashboard variables

You could build one panel per version. When version 3 arrives, somebody must build another. A **variable** solves this. It is a menu at the top of the dashboard, and queries can use the chosen value:

```text
rate(fraud_amount_usd_total{version=~"$version"}[1m])
```

Grafana replaces `$version` with the reader's choice **before** it sends the query. Prometheus never sees the dollar sign.

Where do the menu's options come from? You can ask Prometheus itself:

```text
label_values(fraud_amount_usd_total, version)
```

Read it as: "look at this metric and list every value of the label `version`". When version 3 starts to publish, it appears in the menu by itself.

There are two details to get right:

- Here `version` is a **name**, so there is no dollar sign. `$version` would mean "the value that the reader chose", but this query is what *creates* the choices. The variable would need itself in order to exist.
- `=~` means "matches this pattern", while `=` means "is exactly this text". If the reader chooses both versions, Grafana inserts a pattern that means "v1 or v2". With `=`, Prometheus would look for a version whose name is that whole text, and find nothing.

## Step by step

### 1. Create the metric

Open [`metric_emitter.py`](../stack/app/metric_emitter.py). Near the top, outside every function:

```python
FRAUD_AMOUNT = Counter("fraud_amount_usd_total", "Fraud amount in USD", ["version"])
```

The three parts are the name, a description for humans, and the list of label names.

### 2. Use it

In the function that runs every five seconds:

```python
for version in ("v1", "v1", "v1", "v2"):  # v1 gets three times the traffic
    REQUESTS.labels(version).inc()
    FRAUD_AMOUNT.labels(version).inc(random.uniform(25, 250))
```

`.labels(version)` chooses the series, and `.inc(...)` adds an amount. Here the amount is a random number. In a real service you would add the payment's amount when the model flags it.

### 3. Check the source

Start the stack ([module introduction](../README.md#start-the-stack)) and look at the page:

```bash
curl -s localhost:5000/metrics | grep fraud_amount_usd_total
```

```text
# HELP fraud_amount_usd_total Fraud amount in USD
# TYPE fraud_amount_usd_total counter
fraud_amount_usd_total{version="v1"} 937.3208740985301
fraud_amount_usd_total{version="v2"} 220.09490942088118
```

Run it again after ten seconds. **Both numbers must have grown.** One look is not enough, as you will see below.

If you change the Python file yourself, build the image again with `docker compose up -d --build metric-emitter`. In this stack the code is copied into the image, so a restart alone would run the old version.

### 4. Check the query

In Prometheus at `http://localhost:9090`:

```text
sum by (version) (rate(fraud_amount_usd_total[1m]))
```

I got about 82 for v1 and 23 for v2. That fits: v1 has three times the traffic, and the average amount is 137.50. So we expect 0.6 × 137.50 = 82.50 and 0.2 × 137.50 = 27.50. The numbers are random, so they move around these values.

Does this mean that v1 is the better model? No. It only gets more payments. To compare two versions, divide by the traffic:

```text
sum by (version) (rate(fraud_amount_usd_total[1m]))
  / sum by (version) (rate(flask_http_request_total[1m]))
```

This gives dollars per request, and both versions come out close to 137.

### 5. Create the variable

In the empty Grafana copy, create a new dashboard and open its settings, then **Variables**, then add a variable:

| Field | Value |
|---|---|
| Type | Query |
| Name | `version` |
| Data source | Prometheus |
| Query type | Label values |
| Label | `version` |
| Metric | `fraud_amount_usd_total` |
| Regex | empty |
| Multi-value, Include All | on |

Look at the preview. It must show `v1` and `v2`. If it is empty, stop here and fix it before you build the panel.

### 6. Create the panel

Add a time-series panel, switch from **Builder** to **Code** and enter:

```text
sum by (version) (rate(fraud_amount_usd_total{version=~"$version"}[1m]))
```

Set the unit to US dollars, the legend to `{{version}}`, and put "per second" in the title. Save, then change the menu and watch the lines appear and disappear.

### 7. Compare with the file

In [`fraud-amount.json`](../stack/grafana/dashboards/fraud-amount.json), the variable is under `templating`:

```json
"name": "version",
"type": "query",
"query": "label_values(fraud_amount_usd_total, version)",
"refresh": 2,
"includeAll": true,
"multi": true
```

`"refresh": 2` loads the options again whenever the time range changes. With 1, that happens only when the dashboard is opened.

## What went wrong for me

**I created the counter inside the loop.** My first draft looked like this, shortened:

```python
while True:
    PREDICTION_ACCURACY.set(accuracy)
    fraud_amount_usd_total = Counter("fraud_amount_usd_total", "...", ["version"])
    ...
    time.sleep(5)
```

It never called `.inc()` either, so it could not have counted anything. But there was a worse effect, which I saw only when I ran this case later. The first pass works. On the second pass, the name is already taken:

```text
prometheus_client.registry.DuplicateTimeseries: Duplicated timeseries in CollectorRegistry
```

The error stops the **background thread**, the part of the program that updates the numbers. The web server runs in another thread and does not notice. So `/metrics` still answers 200, Prometheus reports the target as UP, and **every value is frozen**, including accuracy. The charts show calm, flat lines.

This is why step 3 says to look twice.

**I wrote the variable in terms of itself.** I had `label_values(fraud_amount_usd_total, $version)`, with a dollar sign. The panel was right, but the menu had nothing to offer.

**I looked for a text box that was not there.** The query editor was in Builder mode, which offers only menus. The **Code** button next to it opens the text box.

## Break it on purpose

You can see the frozen numbers without Docker. In a virtual environment, run `pip install flask prometheus-client` and save this as `broken.py`:

```python
import threading
import time

from flask import Flask
from prometheus_client import Counter, Gauge, generate_latest

app = Flask(__name__)
TICKS = Gauge("ticks", "How often the loop has run")


def run_forever():
    tick = 0
    while True:
        tick += 1
        TICKS.set(tick)
        Counter("fraud_amount_usd_total", "Fraud amount in USD", ["version"])
        time.sleep(1)


@app.get("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": "text/plain"}


threading.Thread(target=run_forever, daemon=True).start()
app.run(port=5055)
```

Run it, and in a second terminal ask for `curl -s localhost:5055/metrics | grep ticks` several times. The value stays at 2.0. Move the `Counter(...)` line up next to `TICKS`, and it counts again.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Creating a metric in a loop or in a request handler | A duplicate error, or a dead thread | Create it once, at the top |
| `label_values(metric, $version)` | An empty menu | Use the label name, without `$` |
| `version="$version"` with several values chosen | An empty panel | `version=~"$version"` |
| Charting the plain total | A line that always climbs | `rate()` or `increase()` |
| Comparing totals of versions with different traffic | The busier one always wins | Divide by the number of requests |

## In real projects

- **Alert on numbers that stopped changing.** For example, `changes(ticks[5m]) == 0` finds a dead loop that `up` cannot see.
- **Do not use metrics for accounting.** Prometheus estimates between readings and loses a little at restarts. It is right for trends, but the invoice should come from a database.
- **Ask the business what it will decide** with the number. If the answer is "nothing", choose another number.
- **Label by version from the start.** You cannot split old data afterwards.

## Check your understanding

<details>
<summary>1. <code>/metrics</code> returns 200 and the target is UP. Why is that not enough?</summary>

The web page can work while the part that updates the numbers has died. Check that the values change.
</details>

<details>
<summary>2. Why <code>version</code> in <code>label_values(...)</code>, but <code>$version</code> in the panel?</summary>

The first is the name of a label, used to find the possible values. The second is the value that the reader has chosen from them.
</details>

<details>
<summary>3. The fraud total falls from 90,000 to 0 at noon. Did fraud stop?</summary>

No. The program restarted, and its counter began again. A chart with `rate()` or `increase()` handles this.
</details>

## Exercises

1. Add a second panel with `sum by (version) (increase(fraud_amount_usd_total{version=~"$version"}[5m]))` and compare the scales.
2. Add a third version, `v3`, to the emitter and rebuild. Does it appear in the menu without any change to the dashboard?
3. Design a business metric for honest customers who are blocked by mistake. Choose its name, type and labels.

## Summary

Create a metric once at the start, and add to it as things happen. Show a total as a rate or an increase, and compare versions fairly. A variable takes its choices from the labels, so new versions appear by themselves. Always check that numbers move, not only that a page answers.

**Next:** [Day 75](../day-75-broken-monitoring-stack/) hands you a stack in which nothing works.
