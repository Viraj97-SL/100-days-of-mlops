# Day 69: Build a Grafana Table Panel for Per-Feature Data Drift

**Time:** 50 minutes · **Tools:** Prometheus, Grafana, Evidently

## What you will learn

- What data drift is, and why it is an early warning
- How to calculate a drift score (PSI) by hand
- What labels are, and why too many of them can break Prometheus
- When a table is better than a line
- The difference between an instant and a range query in practice

## The problem

The fraud model uses three inputs: the payment **amount**, the **hour** of the day, and the number of payments on that card in the past day (`num_tx_past_day`).

It was trained on last year's payments. Since then the company has raised its prices. The model has never seen so many large amounts, so its answers may no longer be good. The true answers will not be known for weeks.

But you can compare the **inputs** today: do they still look like the training data? Another program already calculates a drift score for each input. The reviewers want one row per input and its latest score, so they can see at a glance *which* input has moved.

You are done when a saved dashboard has a **table** with three rows, one for each input.

## Theory

### What data drift is

A model learns from a sample of the world. **Data drift** means that the inputs it now receives are distributed differently from that sample.

"Distributed" means: how often does each value occur? If half of the training payments were under 50 dollars, and now only a fifth are, the distribution has changed.

Drift is a warning, not proof. The model may cope well with larger amounts. And a model can also become worse without any drift in the inputs, when the *meaning* changes: the same kind of payment used to be honest and is now a common fraud. That is called **concept drift**, and only true answers reveal it.

### Measuring drift: PSI

You need one number that says how far two distributions are apart. A common choice is the **Population Stability Index (PSI)**. Here is the whole method:

1. Divide the values into groups, called **bins**.
2. Calculate the share of the data in each bin, once for the training data and once for the new data.
3. For each bin, calculate `(new - old) × ln(new / old)`, where `ln` is the natural logarithm.
4. Add up the results.

A small example with three bins for the amount:

| Bin | Old share | New share | new - old | ln(new / old) | Product |
|---|---|---|---|---|---|
| under 50 | 0.50 | 0.40 | -0.10 | -0.223 | 0.022 |
| 50 to 200 | 0.30 | 0.30 | 0 | 0 | 0 |
| over 200 | 0.20 | 0.30 | +0.10 | 0.405 | 0.041 |
| | | | | **PSI** | **0.063** |

Why does it work? If a bin did not change, it adds 0. If it grew, both factors are positive. If it shrank, both are negative, and minus times minus is plus. So every change adds to the score, in either direction.

If the last column had moved much more, to shares of 0.20, 0.30 and 0.50, the PSI would be 0.55.

Many teams read the score like this:

| PSI | Common reading |
|---|---|
| below 0.1 | Little change |
| 0.1 to 0.2 | Some change, take a look |
| above 0.2 | Large change |

These limits are a habit, not a law. The result also depends on how many bins you use and how much data you have. Try your own limits on past data before you wake anybody up.

### Labels: one metric, many series

You could create three metrics: `drift_amount`, `drift_hour` and so on. Prometheus has a better way:

```text
data_drift_score{column="amount"} 0.177
data_drift_score{column="hour"} 0.163
data_drift_score{column="num_tx_past_day"} 0.143
```

It is one metric name with a **label** called `column`. Each different label value creates its own time series. One query returns all of them, and when a fourth input is added, it appears without any change to your dashboard.

### Cardinality: when labels go wrong

**Cardinality** is the number of different series. The label values multiply:

- 3 versions × 5 pages × 4 status codes = 60 series. Fine.
- Add a `user_id` label with 100,000 users: 6,000,000 series.

Prometheus keeps recently active series in memory, so the second case can exhaust it and stop your monitoring completely. The rule: use labels for things with a **small, known set** of values, such as a version, a country or a feature. Never use a user, a payment or a request ID. Those belong in logs.

### Why a table, and why "instant"

| Question | Good choice |
|---|---|
| "Is it changing?" | Line chart |
| "Which one, and how much?" | Table or bars |

Reviewers ask "which input?", so a table fits.

A table needs one value per input: the latest. That is an **instant** query, from [Day 68](../day-68-accuracy-panel/). If you leave the query on **range**, you get every reading of the last 15 minutes, hundreds of rows, and nobody can find the answer in them.

## Step by step

### 1. Calculate one PSI yourself

```python
from math import log

reference = [0.50, 0.30, 0.20]
current = [0.40, 0.30, 0.30]
psi = sum((c - r) * log(c / r) for r, c in zip(reference, current))
print(round(psi, 3))
```

```text
0.063
```

`zip` pairs the first old share with the first new share, and so on. If a bin is empty, `log` fails or divides by zero, so real tools replace 0 with a tiny number.

### 2. Let a tool do it on real rows

[Evidently](https://github.com/evidentlyai/evidently) is a Python library for checking data and models. Make some data in a new folder, using this repository's script:

```bash
python -m venv .venv && source .venv/bin/activate
pip install "evidently>=0.7,<0.8" "pandas<3" scikit-learn joblib
python /path/to/100-days-of-mlops/practice/make_data.py .
```

Save this as `drift.py`:

```python
import pandas as pd
from evidently import Report
from evidently.metrics import ValueDrift

reference = pd.read_csv("data/train.csv")
current = reference.copy()
current["amount"] = current["amount"] * 1.5  # prices went up

report = Report([ValueDrift(column=c, method="psi") for c in ("amount", "hour")])
result = report.run(current, reference)
for metric in result.dict()["metrics"]:
    print(metric["metric_name"], float(metric["value"]))
result.save_html("drift.html")
```

It takes the training data as the **reference**, and a copy with 50% higher amounts as the **current** data. Then it compares two columns.

```bash
python drift.py
```

```text
ValueDrift(column=amount,method=psi,threshold=0.1) 2.277331041326754
ValueDrift(column=hour,method=psi,threshold=0.1) 0.0
```

`amount` has drifted a lot. `hour` is identical, so its score is 0. Open `drift.html` in a browser to compare the two shapes.

In the lab, a program like this ran every few seconds and its scores were published for Prometheus. In my rebuilt stack the emitter publishes **random** scores between 0.05 and 0.3 instead. The rest of the chain is the same.

### 3. Look at the series

Start the empty copy from the [module introduction](../README.md#two-ways-to-learn-by-file-and-by-hand). Open `http://localhost:9090` and run:

```text
sort_desc(data_drift_score)
```

When I ran it, I got three series:

| `column` | Value |
|---|---|
| `amount` | 0.282 |
| `num_tx_past_day` | 0.271 |
| `hour` | 0.165 |

`sort_desc` puts the highest first, so the worst input is always the top row.

### 4. Build the table

1. In Grafana, create a new dashboard and add a visualization with the Prometheus data source.
2. In **Code** mode, enter `sort_desc(data_drift_score)`.
3. Open **Options** below the query. Set **Type** to **Instant** and **Format** to **Table**.
4. On the right, open the full list of visualizations (**All visualizations**) and choose **Table**.
5. Click **Run queries**.

### 5. Remove what nobody needs

The table also shows `Time`, `__name__`, `instance` and `job`. They describe where the number came from, not what the reviewer asked.

Open the **Transformations** tab and add **Organize fields by name**. Hide those four, rename `column` to `Feature` and `Value` to `Drift score`. A **transformation** changes the result after the query, only for display. Save the dashboard.

### 6. Compare with the file

The stack's version is [`drift-table.json`](../stack/grafana/dashboards/drift-table.json). The settings you clicked are here:

```json
"expr": "sort_desc(data_drift_score)",
"instant": true,
"range": false,
"format": "table"
```

and the clean-up is under `transformations`, in `excludeByName` and `renameByName`.

## What went wrong for me

I had the query, but could not find where to make it **instant** or how to change the chart into a table. The two settings are in different places. **Instant** belongs to the *query*, so it is under the query box, inside a closed **Options** row. The chart type belongs to the *panel*, so it is on the right, and the short list of suggestions did not show everything until I opened **All visualizations**.

A way to remember it: below the chart is what you ask, on the right is how it looks.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Leaving the query on **Range** | Hundreds of rows, or only one series shown at a time | Choose **Instant** and **Table** format |
| Treating drift as proof of failure | You retrain a model that was fine | Check accuracy when labels arrive |
| Comparing Monday with a whole year | "Drift" that is only the weekday | Compare similar periods |
| Putting IDs in labels | Prometheus runs out of memory | Put IDs in logs |

## In real projects

- **Colour the scores**, for example yellow from 0.1 and red from 0.2, so that a problem stands out without reading.
- **Rank features by importance.** Drift in an input that the model hardly uses matters little.
- **Check for broken data first.** A sudden jump is often a technical fault, such as an amount now sent in cents.
- **Give the program enough rows.** A PSI from 30 payments is mostly chance.

## Check your understanding

<details>
<summary>1. The drift table is all green, but accuracy falls. How can that be?</summary>

Concept drift. The inputs look the same, but the link between input and fraud has changed. Only the true answers show it.
</details>

<details>
<summary>2. Why does a shrinking bin <em>increase</em> the PSI?</summary>

`new - old` is negative, and so is the logarithm of a number below 1. Their product is positive.
</details>

<details>
<summary>3. Somebody wants a <code>card_number</code> label to find drifting customers. What do you say?</summary>

No. Each card would become its own series, which can overload Prometheus. It would also put private data into monitoring. Use logs or a database query.
</details>

## Exercises

1. Calculate by hand the PSI for old shares of 0.6 and 0.4, and new shares of 0.4 and 0.6. Check it with the Python code.
2. In `drift.py`, change 1.5 to 1.05 and then to 1.2. When does the score pass 0.1?
3. Add colour limits at 0.1 and 0.2 to the `Drift score` column.

## Summary

Drift scores warn you that the inputs have changed, before the true answers are known. PSI adds up the change in every bin. Labels give one series per input, an instant query gives the latest value of each, and a table shows which one moved.

**Next:** [Day 70](../day-70-quality-gates/) turns numbers like these into decisions.
