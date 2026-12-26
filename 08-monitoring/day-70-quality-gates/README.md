# Day 70: Enforce Accuracy Gates with an Evidently Test Suite and a Grafana Alert

**Time:** 60 minutes · **Tools:** Evidently, Prometheus, Grafana

## What you will learn

- What a quality gate is, and why one gate is not enough
- How a script tells a CI system to stop
- The parts of a Grafana alert rule, and what each one is for
- Why "no data" must also raise an alarm
- What happens exactly at the limit

## The problem

The team has agreed on a rule: the fraud model must be **more than 80% accurate**. At the moment this rule lives in a document. Nobody checks it.

Two bad things can happen:

1. Somebody releases a new model that is only 75% accurate.
2. A good model is released, and two months later its accuracy slides to 75%.

The first can be stopped **before** release. The second cannot, because it has not happened yet. So you need two guards:

- a script that checks a batch of predictions, and **stops the release** if accuracy is 0.80 or lower, or if 10 or more values are missing
- a Grafana **alert** that fires when live accuracy falls below 0.80

## Theory

### One rule, two places

| | Before release | After release |
|---|---|---|
| Tool | Evidently script in CI | Grafana alert |
| Looks at | One file of predictions with known answers | The live number, all the time |
| Result | The release stops | A person is told |

**CI** (continuous integration) is a system that runs checks each time somebody changes the project. A **quality gate** is a check that can say no.

Think of a factory. Goods are inspected before they leave, and the company still has a phone number for complaints. Neither replaces the other.

### How a script says "stop"

A CI system does not read your text output. It looks at one number, the **exit code**, which every program returns when it ends:

- `0` means success
- anything else means failure

So a script can print `FAIL` in capital letters and still tell CI that all is well, because a Python script that reaches its end returns 0. **A gate that only prints is not a gate.** To say no, it must end with something like `sys.exit(1)`.

### What Evidently does

[Evidently](https://github.com/evidentlyai/evidently) calculates numbers about data and models. The numbers are called **metrics**, and you can attach **tests** to them:

| Code | Meaning |
|---|---|
| `Accuracy()` | Calculate the accuracy |
| `Accuracy(tests=[gt(0.80)])` | Calculate it, and pass only if it is greater than 0.80 |
| `DatasetMissingValueCount(tests=[lt(10)])` | Pass only if fewer than 10 values are missing |

`gt` is "greater than" and `lt` is "less than". Neither includes the limit itself, so an accuracy of exactly 0.80 **fails**. That matches the rule "more than 80%". Whenever you write a limit, ask what should happen exactly on it.

### The parts of an alert rule

Grafana checks an **alert rule** again and again. Four settings define it:

| Part | Question | Here |
|---|---|---|
| Query | Which number? | `avg_over_time(prediction_accuracy[1m])` |
| Condition | What is bad? | below 0.80 |
| Evaluation interval | How often do we look? | every 10 seconds |
| `for` (pending period) | How long must it stay bad? | 10 seconds |

The query uses the average of the last minute, not the newest reading. One low reading is noise.

`for` is a second protection. The rule moves through these states:

```mermaid
stateDiagram-v2
  Normal --> Pending: condition is true
  Pending --> Normal: condition is false again
  Pending --> Firing: still true after "for"
  Firing --> Normal: condition is false
```

Only **Firing** sends a message. The values here are short so that you can watch it happen. For a real model, 10 seconds would be far too nervous.

### No data is not good news

Suppose the whole service crashes. It publishes no accuracy at all. Is the accuracy below 0.80? No, there is nothing to compare. A naive alert stays quiet at the worst possible moment.

Grafana lets you choose what happens in two such cases:

| Setting | Situation |
|---|---|
| `noDataState` | The query worked but returned nothing |
| `execErrState` | The query itself failed, for example because Prometheus is down |

Set both to **Alerting**. A silent smoke detector may mean that there is no fire, or that its battery is empty.

## Step by step

### 1. Make a batch with known answers

You need a table of payments with the true answer and the model's prediction. In a new folder:

```bash
python -m venv .venv && source .venv/bin/activate
pip install "evidently>=0.7,<0.8" "pandas<3" scikit-learn joblib
python /path/to/100-days-of-mlops/practice/make_data.py .
```

This creates `data/test.csv` and a small trained model. Save this as `score.py`:

```python
import joblib
import pandas as pd

df = pd.read_csv("data/test.csv")
model = joblib.load("models/model.pkl")
features = df[["amount", "hour", "num_tx_past_day"]].to_numpy()
df["prediction"] = model.predict(features)
df.to_csv("batch.csv", index=False)

wrong = df.copy()
wrong.loc[:9, "prediction"] = 1 - wrong.loc[:9, "is_fraud"]  # 10 wrong answers
wrong.to_csv("bad_batch.csv", index=False)

print("batch.csv", (df.prediction == df.is_fraud).mean())
print("bad_batch.csv", (wrong.prediction == wrong.is_fraud).mean())
print("share of fraud", df.is_fraud.mean())
```

The second half spoils the first ten rows on purpose, so that you have a bad batch to test with. (`.loc[:9]` includes row 9.)

```bash
python score.py
```

```text
batch.csv 0.875
bad_batch.csv 0.65
share of fraud 0.275
```

Look at the last number. A model that always answers "not fraud" would be right for 72.5% of these rows. So 87.5% is good, but less impressive than it sounds.

### 2. Read the gate

Open [`solution/quality_gate.py`](solution/quality_gate.py). First come the rules:

```python
METRICS = [
    DatasetMissingValueCount(tests=[lt(10)]),
    Accuracy(tests=[gt(0.80)]),
]
```

Then the script tells Evidently which column holds the truth and which holds the prediction:

```python
definition = DataDefinition(
    classification=[
        BinaryClassification(target="is_fraud", prediction_labels="prediction")
    ]
)
```

**Binary classification** means choosing between two answers, here fraud or not. Next it runs the checks:

```python
result = Report(METRICS, include_tests=True).run(batch, None)
```

`include_tests=True` switches the pass or fail part on. The second argument would be a reference dataset for comparisons such as drift. This gate needs none.

The most important line is at the end:

```python
return 1 if failed or len(tests) < len(METRICS) else 0
```

It returns 1 if any test failed, **or if there are fewer results than rules**. Without the second part, a run that checked nothing would count as a pass.

### 3. Run it on both batches

```bash
cp /path/to/100-days-of-mlops/08-monitoring/day-70-quality-gates/solution/quality_gate.py .
python quality_gate.py batch.csv
echo "exit code $?"
```

```text
SUCCESS Count and share of missing values in dataset: Less 10.000
SUCCESS Accuracy metric: Greater 0.800
exit code 0
```

`$?` holds the exit code of the previous command. Now the bad one:

```bash
python quality_gate.py bad_batch.csv
echo "exit code $?"
```

```text
SUCCESS Count and share of missing values in dataset: Less 10.000
FAIL Accuracy metric: Greater 0.800
exit code 1
```

In CI, that 1 stops the release. The project's tests run the gate on three batches: a good one, one with exactly 0.80, and one with ten missing values. The last two must fail.

### 4. Create the alert by hand

Use the empty Grafana copy from the [module introduction](../README.md#two-ways-to-learn-by-file-and-by-hand).

1. Go to **Alerting**, **Alert rules**, **New alert rule**.
2. Name it `Low prediction accuracy`.
3. Choose Prometheus and enter `avg_over_time(prediction_accuracy[1m])` in **Code** mode.
4. Set the condition to **is below** `0.8`.
5. Add a label: `severity` = `high`. You will need it on [Day 72](../day-72-alert-routing/).
6. Create a folder and an evaluation group with an interval of 10 seconds. Set the pending period to 10 seconds.
7. In the settings for no data and errors, choose **Alerting** for both.
8. Under notifications, choose a contact point. If there is none, create one of type **Webhook** with the URL `http://webhook-sink:5000/hook`.
9. Save.

### 5. Read the same rule as a file

The stack keeps it in [`alerts.yml`](../stack/grafana/alerting/alerts.yml). The rule has two steps, A and B:

```yaml
condition: B
for: 10s
noDataState: Alerting
execErrState: Alerting
data:
  - refId: A
    relativeTimeRange: { from: 300, to: 0 }
    datasourceUid: prometheus
    model:
      refId: A
      expr: avg_over_time(prediction_accuracy[1m])
      instant: true
  - refId: B
    datasourceUid: __expr__
    model:
      refId: B
      type: threshold
      expression: A
      conditions:
        - evaluator: { type: lt, params: [0.80] }
```

- **A** asks Prometheus for the number. The name is the fixed `uid` from Day 67, which is why it was worth setting.
- **B** compares A with 0.80. `__expr__` means "calculated by Grafana itself", not by a data source.
- `condition: B` says that B decides.

### 6. Make it fire

Start the original stack, then:

```bash
ACCURACY=0.60 docker compose up -d metric-emitter
```

Open **Alerting**, **Alert rules** and watch the rule go from Normal to Pending to Firing. It takes a little time, because the average must fall first. Then look at the message that arrived:

```bash
curl -s localhost:5001
```

Set it back with `docker compose up -d metric-emitter`.

## What went wrong for me

- **My script could not block anything.** The lab's script printed each result and then ended normally. It would have printed `FAIL` and returned 0, so any CI job would have continued. In my rebuilt version, a failed test returns 1.
- **Grafana would not save the alert.** It said **Contact point is required**. I had described *when* to alert, but not *who* should be told. [Day 72](../day-72-alert-routing/) is about that second half.

The lab also stored each run on an Evidently web page. My stack leaves that out.

## Break it on purpose

Change the last line of your copy of the gate from `sys.exit(main(sys.argv[1]))` to `main(sys.argv[1])`. Run it on `bad_batch.csv`. It still prints `FAIL`, but `echo $?` now says 0. This bug looks fine to a human and is invisible to CI.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Printing a failure without an exit code | The release continues | `sys.exit(1)` |
| Alerting on one raw reading | A false alarm for every bad moment | Average it, and use `for` |
| Leaving `noDataState` unchecked | A crashed service raises no accuracy alert | Set it to Alerting |
| Testing only the good case | You do not know whether the gate can fail | Always try a bad batch |

## In real projects

- **Keep the limit in one place**, such as a settings file, if you can. Here the two guards already differ slightly: exactly 0.80 fails the gate but does not trigger the alert, which needs a value *below* 0.80.
- **Compare with a simple baseline.** "Better than always saying no" is a useful extra rule.
- **Check enough rows.** With 40 rows, one single answer changes accuracy by 2.5 points.
- **Write down what to do.** A link in the alert to a short instruction saves time at night.

## Check your understanding

<details>
<summary>1. Why is the check before release not enough?</summary>

It judges the model on data from that day. The world can change afterwards, and only a live check notices.
</details>

<details>
<summary>2. The accuracy is 0.75 for five seconds and then returns to 0.85. Does the alert fire?</summary>

No. The one-minute average hardly moves, and the condition would also have to stay true for the pending period.
</details>

<details>
<summary>3. Why does the gate check that <code>len(tests)</code> is not smaller than <code>len(METRICS)</code>?</summary>

If the library returned no results, zero tests would have failed. Without this check, "nothing was tested" would look like "everything passed".
</details>

## Exercises

1. Create a batch with ten empty values in the `amount` column and confirm that the first rule fails.
2. Add a third rule: `Recall` must be greater than 0.70. It is also in `evidently.metrics`.
3. Run `docker compose stop metric-emitter` in the original stack and wait. Which setting makes the alert fire?

## Summary

A gate before release stops bad models, and an alert after release catches good models that decay. A gate must return an error code, not only print one. An alert needs a smoothed number, a waiting time, and a plan for when no data arrives.

**Next:** [Day 71](../day-71-model-overview/) puts the most important signals on one screen.
