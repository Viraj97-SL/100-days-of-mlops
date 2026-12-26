# Day 62: Implement A/B Testing for Model Deployment

**Time:** 45 minutes · **Tools:** Flask, scikit-learn

## What you will learn

- What an A/B test is, and how it differs from a canary and shadow mode
- How to split traffic with a random number
- Why the split should be by customer, not by request
- Why 40 requests cannot tell you which fraud model is better

## The problem

The team has a new fraud model, **v2**. In the notebook it scores better than **v1**, the one in use. But the notebook used last year's data. Does v2 also do better on real customers, today?

You could switch and hope. If v2 is worse, all customers feel it, and because everything changed at once, you could not separate the effect of the model from the effect of a busy weekend.

Instead, the team wants both models running at the same time, behind one address:

1. about **80%** of requests go to v1, and **20%** to v2
2. each answer contains the prediction **and** the name of the model that made it

A server that loads both models exists. The part that chooses between them is missing.

## Theory

### What an A/B test is

An **A/B test** gives two versions to two groups **at the same time**, and then compares the results. Medicine does the same: one group gets the new drug, the other the old one. Both live through the same winter, so the winter cannot explain the difference.

"At the same time" is the key. If you ran v1 in November and v2 in December, you would be comparing two months, not two models.

For it to be fair, the groups must be alike. The most reliable way to get that is to choose **at random**.

### A/B, canary and shadow

These three are often confused. They answer different questions.

| | A/B test (today) | Canary ([Day 65](../day-65-canary-rollout/)) | Shadow mode |
|---|---|---|---|
| Question | Which is **better**? | Is the new one **safe**? | What **would** the new one say? |
| Who gets the new model's answer | A fixed share | A small share that grows | Nobody |
| You measure | Business results, such as fraud caught | Errors, response time | Differences between the answers |
| It ends | When you have enough data | When it reaches 100%, or is stopped | When you trust it |
| Risk to customers | Some | Small | None |

In **shadow mode**, each request goes to both models. The customer gets v1's answer, and v2's answer is only written to a log. It is the safest first step.

### Splitting with a random number

`random.random()` returns a number from 0 up to, but not including, 1. All values are equally likely, so 80% of them are below 0.8.

```text
0 ────────────────────────────── 0.8 ─────── 1
        v1 (80%)                     v2 (20%)
```

Random does not mean exact. Throw a coin 10 times, and you will not always get 5 heads. With 200 requests you expect 160 for v1, but the result varies by about 6 in either direction, and sometimes by more. A test that demands exactly 160 would fail most of the time.

### What should you randomise?

This is the most important design question in an A/B test. The thing that you assign to a group is called the **randomisation unit**.

If the unit is the **request**, the choice is made anew each time. The same customer pays three times today and may meet v1, v2 and v1 again. With 10 payments, 89% of customers would meet both models. That causes two problems:

- **The customer sees a system that contradicts itself.** The same kind of payment is blocked in the morning and accepted in the evening.
- **You cannot measure anything about customers.** If someone closes their account, which model was it?

If the unit is the **customer**, each person always gets the same model. For most product questions, this is the right choice.

You do not need a database to remember who belongs where. Use a **hash**: a function that turns a text into a number that looks random, but is always the same for the same text.

### How many requests are enough?

Suppose v2 received 40 payments. In our example, 1 payment in 100 is fraud. So you expect 0.4 fraud cases in the group, and with a probability of 67% there is **none at all**. You have learnt nothing about how well v2 catches fraud.

The number you need depends on two things: how rare the event is, and how small a difference you want to detect. For example, v1 catches 80% of fraud, and you want to notice if v2 catches 85%. A standard formula (5% false alarms, 80% chance of detecting a real difference) gives roughly:

| Step | Number |
|---|---|
| Fraud **cases** needed per model | about 900 |
| Payments for v2, if 1% are fraud | about 90,000 |
| Payments in total, if v2 gets 20% | about 450,000 |

Work this out **before** the test starts. If you look every day and stop as soon as v2 is ahead, you will often stop on a lucky day.

## Step by step

### 1. Prepare

[Set up once](../README.md#set-up-once) created two models: `model_v1.pkl` with 10 trees and `model_v2.pkl` with 50.

### 2. Load both models

Open [`solution/ab_server.py`](solution/ab_server.py):

```python
models = {name: joblib.load(f"{FOLDER}/model_{name}.pkl") for name in ("v1", "v2")}
```

This builds a dictionary with two entries, `"v1"` and `"v2"`. Both models are loaded at startup, so a switch between them costs no time.

### 3. Choose, predict, and say who answered

```python
version = "v1" if random.random() < V1_SHARE else "v2"
prediction = int(models[version].predict(row)[0])
return jsonify(is_fraud=prediction, model_version=version)
```

The first line is the whole router. `V1_SHARE` is 0.8. The second line uses the chosen name to pick the model.

`model_version` is the most important field in the reply. Without it, you have a pile of predictions and no way to say which model made which. The experiment would still run, and it would teach you nothing.

### 4. Run it

From this lesson's folder:

```bash
MODEL_DIR=~/serving-practice/models python solution/ab_server.py
```

In a second terminal, send the same payment a few times:

```bash
for i in 1 2 3 4 5 6; do
  curl -s -X POST localhost:8085/predict -H 'Content-Type: application/json' \
    -d '{"amount":3200,"hour":23,"num_tx_past_day":5}'
done
```

```text
{"is_fraud":1,"model_version":"v1"}
{"is_fraud":1,"model_version":"v1"}
{"is_fraud":1,"model_version":"v1"}
{"is_fraud":1,"model_version":"v2"}
{"is_fraud":1,"model_version":"v1"}
{"is_fraud":1,"model_version":"v1"}
```

It is one customer with one payment, and the model changed in the middle. That is the problem from the theory section, on your own screen.

### 5. Count the split

```bash
for i in $(seq 200); do
  curl -s -X POST localhost:8085/predict -H 'Content-Type: application/json' \
    -d '{"amount":3200,"hour":23,"num_tx_past_day":5}'
done | grep -o '"v[12]"' | sort | uniq -c
```

`grep -o` keeps only the matching text, and `sort | uniq -c` counts equal lines. I ran this three times:

| Run | v1 | v2 |
|---|---|---|
| 1 | 158 | 42 |
| 2 | 164 | 36 |
| 3 | 161 | 39 |

None is exactly 160 and 40, and all are fine. The [tests](../../tests/test_serving.py) allow 20 either way.

### 6. Choose by customer instead

Try this in a separate file:

```python
import hashlib


def pick_version(customer_id: str) -> str:
    text = f"fraud-model-test-1:{customer_id}"
    number = int(hashlib.sha256(text.encode()).hexdigest(), 16) % 100
    return "v1" if number < 80 else "v2"
```

- `sha256` turns the text into a very large number that looks random.
- `% 100` keeps the remainder after dividing by 100, a number from 0 to 99.
- Below 80 means v1, which gives 80%.
- The name of the test is part of the text. In your next test, change it. Otherwise the same people are always in the "new" group.

I called it three times for `customer-17` and got `v1` each time. For 10,000 made-up customers, 7,892 went to v1 and 2,108 to v2.

Do not use Python's built-in `hash()` for this. For text, it gives different numbers each time Python starts.

## What went wrong for me

My notes for this lab contain the task and the finished code, but no failed attempts. The weakness is in the design. The lab asks for a random choice per request, and my version does exactly that. It passes the check, and it would still be a poor experiment, because a customer who pays twice can meet both models.

## Common mistakes

| Mistake | Result |
|---|---|
| Not returning or logging the version | You cannot compare anything |
| A new random choice for every request | Customers meet both models |
| Expecting exactly 80 and 20 | You search for a bug that does not exist |
| Stopping as soon as v2 is ahead | You often pick a winner by luck |

## In real projects

- **Log every prediction with its version**, the time and an ID. Fraud is often confirmed weeks later, when a customer complains. Only then can you join the true outcome to the prediction.
- **A blocked payment has no outcome.** If the model stops it, you never learn whether it was fraud. Plan for this, for example by sending some flagged cases to a person.
- **Start in shadow mode.** Move to an A/B test when the new model behaves sensibly.
- **Decide in advance** what you measure, how long you run, and when you stop early for safety.

## Check your understanding

<details>
<summary>1. Out of 200 requests, v1 got 171. Is the code broken?</summary>

It is possible but unusual: 171 is 11 more than expected, and the typical variation is about 6. Run it again with more requests before you decide.
</details>

<details>
<summary>2. The new model has never seen real traffic. A/B test, canary or shadow?</summary>

Shadow first. It shows how the model behaves on real data, and no customer is affected.
</details>

<details>
<summary>3. Why is a hash better than storing each customer's group in a table?</summary>

There is nothing to store, look up or keep in sync. Every server computes the same answer from the ID.
</details>

## Exercises

1. Add a `customer_id` to the request, and use `pick_version` in the server. Send 20 requests for the same customer.
2. Add shadow mode: always answer with v1, run v2 as well, and log a line when they disagree.
3. Run the count with 20 requests and with 2,000. How far is each from 80%, in percentage points?

## Summary

An A/B test runs two models at the same time and compares real results. The split is one line of code. The hard parts are labelling each answer, choosing the randomisation unit, and collecting enough data to be sure.

**Next:** [Day 63](../day-63-async-redis/) handles predictions that take too long to wait for.
