# Day 68: Build a Grafana Time-Series Panel for Prediction Accuracy

**Time:** 40 minutes · **Tools:** Prometheus, Grafana

## What you will learn

- The three common types of metric: counter, gauge and histogram
- Why live accuracy is harder to know than it sounds
- How Grafana turns a query into a line
- How to smooth a noisy line, and what smoothing costs you
- How the scale of a chart can mislead people

## The problem

Someone asks: "Is the fraud model getting worse?" You can look up the current accuracy, 0.85. But that does not answer the question. Was it 0.95 last week? Is it falling, or does it always wobble between 0.83 and 0.87?

One number describes now. "Getting worse" is about change, so you need a line over time.

You are done when a saved dashboard has a **time-series panel** that shows `prediction_accuracy`, with an axis and a unit that a reader understands without help.

This looks close to Day 67, and I asked myself whether it was the same task. The difference: Day 67 proved that data arrives. Today is about showing one particular number so that it answers a question.

## Theory

### Three types of metric

| Type | Behaviour | Everyday example | In our stack |
|---|---|---|---|
| **Counter** | Only goes up, or starts again at 0 after a restart | Distance counter in a car | `flask_http_request_total` |
| **Gauge** | Goes up and down | Speedometer | `prediction_accuracy` |
| **Histogram** | Counts how many values fall into each size range | Exam results grouped by grade | `model_inference_duration_seconds` |

The type decides how you may query it. You can read a gauge directly: the speed now is 60. A counter's raw value is rarely useful: "84,312 kilometres" does not tell you how fast you are going. Counters need the `rate()` function, and histograms need a little more. Both come on [Day 71](../day-71-model-overview/).

Accuracy can rise and fall, so it is a gauge.

### Where does live accuracy come from?

**Accuracy** is the share of predictions that were right. If 85 of 100 were right, accuracy is 0.85.

To calculate it, you must know the correct answers. During training you have them. In production you do not: when a payment arrives, nobody knows yet whether it is fraud. A customer may report it weeks later. The delay between a prediction and its true answer is called **label delay**.

So a live accuracy number always describes an **older** group of predictions, or a small sample that somebody checked by hand. This is why teams also watch the *inputs*, which are known at once. That is [Day 69](../day-69-drift-table/).

In our stack this problem is hidden, because the emitter makes up a value around 0.85.

There is a second limit. Suppose 2 of 100 payments are fraud. A model that always says "not fraud" has an accuracy of 98% and catches nobody. For rare events, also watch **recall** (the share of fraud that was caught) and **precision** (the share of alarms that were right).

### Instant queries and range queries

Prometheus answers two kinds of question:

| Query | Question | Answer | Used by |
|---|---|---|---|
| **Instant** | "What is the value now?" | One value per series | Single numbers, tables |
| **Range** | "What was the value from 14:00 to 14:15, every 10 seconds?" | Many values per series | Line charts |

The gap between two answers is the **step**. Grafana chooses it from the time range and the width of the panel. If you look at one year, it cannot draw every 5-second reading, so it takes far fewer points. A dip of ten seconds can vanish from such a chart. Zoom in before you say that nothing happened.

### Smoothing

A line that jumps up and down is hard to read. You can average the last minute at each point:

```text
avg_over_time(prediction_accuracy[1m])
```

`[1m]` means "all the readings from the last minute". This is called a **range selector**. At one moment I got these answers:

| Query | Result |
|---|---|
| `prediction_accuracy` | 0.867 |
| `avg_over_time(prediction_accuracy[1m])` | 0.846 |

The first is one reading, and it happened to be high. The second is a calmer picture of the last 12 readings.

Smoothing has a price: it reacts later. If accuracy suddenly falls from 0.85 to 0.60, the one-minute average needs time to follow. A longer window means less noise and a slower alarm.

### The axis tells a story too

The same data can look like a disaster or like nothing at all:

- An axis from 0.84 to 0.86 turns normal noise into cliffs.
- An axis from 0 to 1 makes a harmful fall from 0.85 to 0.78 look like a small bend.

If you let Grafana choose, the axis fits the data and changes as the data changes. For a number with known limits, fix the axis yourself. The panel here runs from 0.5 to 1, which leaves room to see a real fall. Because it does not start at 0, the labels on the axis matter.

## Step by step

### 1. Start with the question

Write down what the panel must answer: "Is accuracy falling?" That gives you the chart type (a line), the time range (long enough to see a trend) and the axis (fixed).

### 2. Test the query first

In the empty copy from the [module introduction](../README.md#two-ways-to-learn-by-file-and-by-hand), with the data source from Day 67, open **Explore** in the left menu. It runs queries without saving anything.

Choose Prometheus, switch to **Code**, enter `prediction_accuracy` and run it. If this is empty, stop and check the target as on Day 67.

### 3. Create the panel

1. Go to **Dashboards**, **New**, **New dashboard**, and add a visualization.
2. Choose the data source, switch to **Code** and enter `prediction_accuracy`.
3. In the list of visualizations on the right, choose **Time series**.
4. Set the panel options on the right:

| Setting | Value | Why |
|---|---|---|
| Title | `Accuracy over time` | A chart without a title is a puzzle |
| Unit | Percent (0.0-1.0) | Shows 0.85 as 85% |
| Min / Max | `0.5` / `1` | Keeps the axis still |
| Legend (query options) | Custom: `accuracy` | Replaces a long technical name |

There are two percent units. The other one, **Percent (0-100)**, would show 0.85 as "0.85%".

### 4. Set the time and save

At the top right, choose "Last 15 minutes" and a refresh of 10 seconds. Then save the dashboard with a clear name.

### 5. Read the same panel as a file

Grafana stores a dashboard as JSON, a text format for structured data. The stack's version is [`accuracy.json`](../stack/grafana/dashboards/accuracy.json). These are the parts that matter:

```json
"type": "timeseries",
"targets": [
  {
    "refId": "A",
    "expr": "prediction_accuracy",
    "legendFormat": "accuracy"
  }
],
"fieldConfig": {
  "defaults": { "unit": "percentunit", "min": 0.5, "max": 1 }
}
```

- `type` is the kind of chart.
- `targets` holds the queries. `expr` is the PromQL, and `refId` gives the query a letter so other settings can refer to it.
- `percentunit` is the internal name of the unit you chose.

You do not have to write this by hand. Build the panel with the mouse, open the dashboard's export or settings page, and copy the JSON.

A second file, [`provider.yml`](../stack/grafana/dashboards/provider.yml), tells Grafana which folder to load dashboards from. Without it, the JSON files are ignored.

### 6. Make the line move

Start the original stack as shown in the [module introduction](../README.md#start-the-stack) and open **Day 68: Prediction accuracy**. Then lower the accuracy:

```bash
ACCURACY=0.60 docker compose up -d metric-emitter
```

Writing `ACCURACY=0.60` before the command sets a variable for that command only. Compose passes it to the emitter and recreates that one container. Within seconds the line falls to about 60%.

Put it back:

```bash
docker compose up -d metric-emitter
```

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Using `rate()` on accuracy | The result has no useful meaning | `rate()` is for counters only |
| Choosing **Percent (0-100)** | The chart says 0.85% | Choose **Percent (0.0-1.0)** |
| Letting the axis scale itself | Noise looks like a crisis | Fix the minimum and maximum |
| Using a single-number panel | You cannot see a trend | Use a time series for "is it changing?" |
| Leaving without saving | The panel is gone | Save, then reload the page to check |

## In real projects

- **Show the number of labelled predictions next to accuracy.** An accuracy based on 12 checked payments is close to a guess.
- **Mark releases on the chart.** Grafana calls these annotations. "It fell right after the release" is the most useful fact you can have.
- **Draw the limit.** A line at 0.80 lets a reader judge the value without knowing the project.
- **Split by group when you can.** An average of 0.85 can hide a country where the model gets 0.60.

## Check your understanding

<details>
<summary>1. Is "number of payments waiting to be checked" a counter or a gauge?</summary>

A gauge. The queue grows and shrinks. "Payments checked since start" would be a counter.
</details>

<details>
<summary>2. Why can you not calculate today's true fraud accuracy tonight?</summary>

The true answers are not known yet. Many frauds are reported days or weeks later. This is label delay.
</details>

<details>
<summary>3. A colleague looks at a one-year chart and says there was never a drop. Are they right?</summary>

Perhaps not. Over a year, Grafana draws only a small part of the readings, so a short drop may be missing. Zoom in.
</details>

## Exercises

1. Add a second query, `avg_over_time(prediction_accuracy[1m])`, to the same panel. Lower the accuracy and compare how fast the two lines fall.
2. Add a threshold line at 0.80 in the panel settings.
3. Remove the minimum and maximum, reload, and describe how your impression of the data changes.

## Summary

A gauge such as accuracy can be charted directly. A line answers "is it changing?", which a single number cannot. Smoothing makes it calmer but slower, and the axis you choose decides what people believe.

**Next:** [Day 69](../day-69-drift-table/) watches the inputs, which you can check long before the true answers arrive.
