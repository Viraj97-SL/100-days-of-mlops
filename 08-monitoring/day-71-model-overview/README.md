# Day 71: Build a 4-Panel Model-Overview Grafana Dashboard

**Time:** 75 minutes · **Tools:** Prometheus, PromQL, Grafana

## What you will learn

- How to choose what belongs on a dashboard
- How to turn a counter into "requests per second" with `rate()`
- How `sum by` combines series
- Why the average hides slow requests, and what a percentile is
- How `histogram_quantile` works, with numbers you can check by hand

## The problem

It is 3 a.m. and a phone rings: "Something is wrong with fraud detection." The engineer on call opens a laptop. They did not build the model. There are twenty dashboards, and nobody has told them which one matters.

They need **one screen** that answers four questions in ten seconds:

1. Are requests arriving?
2. Is the model fast enough?
3. Is it still accurate?
4. Do the inputs look normal?

You are done when one saved dashboard has four panels, one for each question, with a chart type that suits it.

## Theory

### A dashboard answers questions

It is tempting to add a chart for every number you have. The result is a wall of lines that nobody reads. Work the other way round: write down the questions, and give each one a panel. If you cannot say what somebody would *do* when a chart looks bad, leave it out.

A good starting list for any service is **traffic, errors, latency** and **saturation** (how full the system is). For a model, add **accuracy** and **drift**. Our emitter publishes no errors and no saturation, so this dashboard shows the other four. A real one should have errors too.

### Counters need `rate()`

`flask_http_request_total` is a counter. It says "1,284 requests since the start". Drawn on a chart, it is a line that always climbs, and it looks healthy even when traffic has halved.

What you want is its **speed**:

```text
rate(flask_http_request_total[1m])
```

This takes the readings of the last minute and returns the average increase **per second**. A small example, with one reading every 15 seconds:

| Time | 30 s | 45 s | 60 s | 75 s | 90 s |
|---|---|---|---|---|---|
| Counter | 30 | 45 | 60 | 75 | 90 |

At 90 seconds, the counter has grown by 60 in 60 seconds, so the rate is **1 per second**. I checked this with Prometheus's own test tool.

Now the program restarts and the counter begins again at zero:

| Reading | 160 | 10 | 40 | 70 | 100 |
|---|---|---|---|---|---|

Subtracting the first from the last gives -60, which is nonsense. `rate()` notices that the value fell, knows that a counter never falls, and treats it as a restart. It counts 10 + 30 + 30 + 30 = 100.

The time in square brackets needs care. `rate()` needs **at least two readings** inside it. With a scrape every 5 seconds, `[1m]` holds about 12. With a scrape every minute, `[1m]` would often hold only one, and the panel would be empty. A common rule is at least four times the scrape interval.

### Combining series with `sum by`

The counter has a `version` label, so `rate()` returns one result per version:

| Query | Result |
|---|---|
| `rate(flask_http_request_total[1m])` | v1: 0.6, v2: 0.2 (and more labels) |
| `sum(rate(flask_http_request_total[1m]))` | 0.8 |
| `sum by (version) (rate(flask_http_request_total[1m]))` | v1: 0.6, v2: 0.2 |

`sum` adds everything. `sum by (version)` adds everything **except** that it keeps the versions apart. The difference from the first row appears in real life: with five servers, the first query returns ten lines, and `sum by (version)` still returns two.

The order matters: **first `rate`, then `sum`**. If you add the counters first, one restarting server makes the total fall, and `rate()` would read that as a restart of everything.

### Why the average lies

Twenty requests take this long: eighteen take 20 ms, one takes 900 ms and one takes 2,000 ms.

| Measure | Value | What it says |
|---|---|---|
| Average | 163 ms | Describes nobody. No request took anything like it |
| Median (p50) | 20 ms | Half were this fast or faster |
| 95th percentile (p95) | 900 ms | 95% were this fast or faster |

A **percentile** answers: "how long did it take for this share of requests?" The p95 shows what your unluckiest customers feel, without letting one extreme case decide everything. For latency, always prefer it to the average.

### How a histogram works

To find a percentile exactly, you would have to keep every single measurement. Prometheus does not. A **histogram** keeps a few counters instead, one for each limit:

| Bucket | Meaning | Count |
|---|---|---|
| `le="0.1"` | took 0.1 s or less | 60 |
| `le="0.25"` | took 0.25 s or less | 90 |
| `le="0.5"` | took 0.5 s or less | 100 |
| `le="+Inf"` | all of them | 100 |

`le` means "less than or equal". The counts are **cumulative**: the 90 includes the 60.

Now find the p95 of these 100 requests:

1. We are looking for number 95 in order of speed.
2. Up to 0.25 s there are only 90. Up to 0.5 s there are 100. So number 95 is in the bucket between 0.25 and 0.5.
3. It is the 5th of the 10 in that bucket, which is halfway.
4. Halfway between 0.25 and 0.5 is **0.375 s**.

That is what `histogram_quantile(0.95, ...)` does, and Prometheus gave me the same 0.375.

Step 4 is a **guess**. It assumes that the values are spread evenly inside the bucket. So the answer can only be as good as your bucket limits.

### Reading the full query

```text
histogram_quantile(0.95, sum by (le) (rate(model_inference_duration_seconds_bucket[1m])))
```

Read it from the inside out:

1. `..._bucket` is the set of bucket counters.
2. `rate(...[1m])` finds how fast each one grew in the last minute, so old requests do not count.
3. `sum by (le)` adds the servers together but keeps the buckets apart. If you forget `le`, there are no buckets left to work with, and the result is empty.
4. `histogram_quantile(0.95, ...)` finds the position.

### Choosing the chart type

| Question | Type in Grafana | Why |
|---|---|---|
| How does it change? | Time series | Shows a direction |
| What is it now? | Stat | One big number, readable from far away |
| Which is highest? | Bar gauge | Compares lengths side by side |
| Exact values | Table | Precise, but slower to read |

## Step by step

### 1. Try each query on its own

Start the stack ([module introduction](../README.md#start-the-stack)), wait a minute, open `http://localhost:9090` and run the queries one at a time. My results:

| Query | Result |
|---|---|
| `sum by (version) (rate(flask_http_request_total[1m]))` | v1 0.6, v2 0.2 |
| `prediction_accuracy` | 0.867 |
| `data_drift_score` | three values, one per `column` |
| the full p95 query above | 0.229 |

You can check the first against the code. In [`metric_emitter.py`](../stack/app/metric_emitter.py), v1 gets three requests every 5 seconds, and 3 / 5 = 0.6.

### 2. Question the p95

The result was 0.229 s. But look at how the emitter makes up its latencies:

```python
LATENCY.observe(random.uniform(0.005, 0.15))
```

No request ever takes longer than **0.15 s**. How can 95% take up to 0.229?

Because of the buckets. The limits are 0.1 and then 0.25. All slow requests fall between them, and Prometheus assumes that they fill that space evenly up to 0.25. In reality they stop at 0.15. The true p95 is about 0.143.

Nothing is broken, and the panel is still useful for spotting change. But if your promise to customers is 0.2 s, this chart would show a problem that does not exist. **Put bucket limits near the values you care about**, here for example 0.15 and 0.2.

### 3. Build the four panels

In the empty Grafana copy, create a dashboard and add four visualizations. Use **Code** mode for each query.

| Title | Type | Query | Unit |
|---|---|---|---|
| Requests per second | Time series | `sum by (version) (rate(flask_http_request_total[1m]))` | requests/sec |
| 95th percentile latency | Time series | the p95 query above | seconds |
| Accuracy | Stat | `prediction_accuracy` (Instant) | Percent (0.0-1.0) |
| Drift by feature | Bar gauge | `data_drift_score` (Instant) | none |

For the first panel, set the legend to `{{version}}`, and for the last to `{{column}}`. Grafana replaces the name in double brackets with the value of that label.

### 4. Add colour with a meaning

On the Accuracy panel, set **Thresholds**: red as the base, and green from `0.8`. This is the same limit as on [Day 70](../day-70-quality-gates/), so the colour and the alarm agree. Colour is only helpful when it means the same thing everywhere.

### 5. Arrange, save and test

Put the most urgent panel at the top left, where eyes start. Make panels that belong together the same height. Save.

Then test the dashboard with a person who did not build it. Ask: "Is the model healthy?" If they need an explanation, improve the titles.

### 6. Compare with the file

The stack's version is [`model-overview.json`](../stack/grafana/dashboards/model-overview.json). Position and size are in `gridPos`:

```json
"gridPos": { "h": 8, "w": 12, "x": 12, "y": 0 }
```

A dashboard is 24 units wide. `w: 12` is half of it, and `x: 12` starts in the middle, so this is the right half of the top row.

The project's tests load every dashboard from Grafana and send each panel's query to Prometheus. A panel without data fails the test.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Drawing a counter without `rate()` | A line that always climbs | Use `rate()` |
| `rate(sum(...))` | Wrong values after a restart; Prometheus rejects the simple form | `sum(rate(...))` |
| Leaving out `le` in `sum by` | The p95 panel is empty | `sum by (le)` |
| Averaging the p95 of several servers | A number without meaning | Add the buckets first, then calculate |
| Window as short as the scrape interval | Empty panels | At least four times as long |

## In real projects

- **Add errors.** Fast answers can be fast because they all fail.
- **Put links on the panels** to the logs and to more detailed dashboards. The overview says *that* something is wrong, the details say *why*.
- **Use the same time range for all panels**, so that events line up vertically.
- **Delete dashboards that nobody opens.** At 3 a.m., twenty choices are worse than one.

## Check your understanding

<details>
<summary>1. A counter shows 5,000 now and showed 4,400 one minute ago. What is the rate?</summary>

600 in 60 seconds, so about 10 per second.
</details>

<details>
<summary>2. In the bucket table above, what is the p50?</summary>

Number 50 of 100 is in the first bucket, which holds 60 values from 0 to 0.1 s. 50/60 of the way to 0.1 is about 0.083 s. Prometheus gives the same answer.
</details>

<details>
<summary>3. The average latency is 50 ms and the p95 is 3 s. What is happening?</summary>

Most requests are fast, but at least one in twenty is very slow. Look for something that affects only some of them, such as large inputs or one bad server.
</details>

## Exercises

1. Add a p50 line to the latency panel. What does the gap between p50 and p95 tell you?
2. In a copy of the stack, add bucket limits at 0.15 and 0.2 in `metric_emitter.py`, rebuild with `docker compose up -d --build`, and compare the p95.
3. Change the window of the request panel from `[1m]` to `[5s]`. Explain what you see.

## Summary

Start with questions, then choose panels. Use `rate()` for counters and combine with `sum by` afterwards. Percentiles show what slow customers feel, but a histogram's answer is an estimate that depends on its bucket limits.

**Next:** [Day 72](../day-72-alert-routing/) makes sure that somebody is told, because nobody watches a dashboard all night.
