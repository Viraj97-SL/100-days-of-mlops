# Day 65: Simulate a Canary Rollout for Model Updates

**Time:** 45 minutes · **Tools:** Python (no extra libraries)

## What you will learn

- What a canary release is, and why it is safer than switching at once
- How an automatic rollback decides
- Why a small sample gives a noisy error rate
- How to test a decision rule by running it thousands of times

## The problem

Version 2 of the fraud API is ready. If you replace v1 with v2 in one step and v2 has a fault, **every** payment fails until somebody notices.

The team wants to release in three phases, and to stop automatically if v2 misbehaves:

| Phase | v1 | v2 |
|---|---|---|
| 1 | 95% | 5% |
| 2 | 70% | 30% |
| 3 | 0% | 100% |

In each phase, 100 requests arrive. If more than 5% of the requests that v2 handled have failed, everything goes back to v1. Otherwise the next phase starts.

Before they try this with real traffic, they practise with a **simulation**: a small Python program that throws dice instead of sending requests. The program exists, but the traffic shares are missing, and the rollback limit is set to 100%. With that limit, the rollout could never stop, not even if every single request failed.

The job looks finished when the program prints `OUTCOME: PROMOTED`. We will then ask a harder question: **how much is that one result worth?**

## Theory

### Where the name comes from

Coal miners used to take a canary underground. The bird was more sensitive to poisonous gas than people were. If it became ill, the miners left while they still could.

A **canary release** sends a small share of real traffic to the new version first. If it fails, few users are hurt, and you go back. The difference from an [A/B test](../day-62-ab-testing/) is the question. An A/B test asks "which is better?". A canary asks "is it broken?".

```mermaid
flowchart LR
  P1["Phase 1: 5%"] --> C1{"error rate over 5%?"}
  C1 -->|"no"| P2["Phase 2: 30%"] --> C2{"over 5%?"}
  C2 -->|"no"| P3["Phase 3: 100%"] --> C3{"over 5%?"}
  C3 -->|"no"| OK["PROMOTED"]
  C1 -->|"yes"| RB["ROLLED BACK to v1"]
  C2 -->|"yes"| RB
  C3 -->|"yes"| RB
```

### Error rate and threshold

The **error rate** is the number of failed requests divided by all requests. A **threshold** is the limit at which you act.

- **Too high**, and a broken version does a lot of damage before the rollout stops.
- **Too low**, and a healthy version is thrown out because of a few normal errors.

Healthy systems have errors too: a lost connection, a timeout. In our simulation, a healthy v2 fails in 2% of cases. With a limit of 5%, there seems to be plenty of room.

### What you see is not what is true

Here is the central idea of the lesson. There are two different error rates:

- the **true** rate: 2%, a property of v2 that nobody can see directly
- the **observed** rate: what you count in the requests that happened to arrive

Throw a fair coin 5 times. You may well get 4 heads. That does not mean that the coin shows heads 80% of the time. Your sample was small. With 5,000 throws, you would be very close to 50%. Statisticians call this **sampling noise**: the smaller the sample, the more the observed rate jumps around the true one.

### Phase 1 has about five requests

Do the sum: 5% of 100 requests is **5 requests**. In 2,000 runs with different dice, I saw between 0 and 16 in phase 1, and about 5 on average.

With 5 requests, the observed error rate can only be one of these:

| Errors | Observed rate | Over 5%? |
|---|---|---|
| 0 | 0% | no |
| 1 | 20% | **yes** |
| 2 | 40% | **yes** |

There is nothing in between. The rule "more than 5%" really means "one single error". So what are the chances of at least one error in 5 requests?

- **Healthy v2 (2% errors).** Each request succeeds with probability 0.98. All five succeed with 0.98 × 0.98 × 0.98 × 0.98 × 0.98 = 0.904. So in **about 10%** of cases, a healthy version is thrown out.
- **Broken v2 (10% errors).** All five succeed with 0.90 multiplied five times, which is 0.59. So in **59%** of cases, the broken version passes phase 1 unnoticed.

Phase 1 makes both kinds of mistake. A **false alarm** stops a good version. A **miss** lets a bad one through. More requests reduce both. Moving the threshold only trades one for the other.

## Step by step

### 1. Look at the plan

Open [`solution/canary_deploy.py`](solution/canary_deploy.py). The policy is at the top:

```python
PHASES = [(0.95, 0.05), (0.70, 0.30), (0.00, 1.00)]  # (v1 share, v2 share)
ROLLBACK_THRESHOLD = 0.05
REQUESTS_PER_PHASE = 100
```

Keeping the rules apart from the code that applies them means that you can review or change them without touching any logic.

### 2. Throw the dice

```python
for _ in range(requests):
    if rng.random() >= v1_share:
        v2_requests += 1
        errors += rng.random() < v2_error_rate
return v2_requests, errors
```

There are two dice for each request. The first decides which version gets it, exactly as on Day 62. If it goes to v2, the second decides whether it fails. `rng.random() < v2_error_rate` is `True` or `False`, and Python counts `True` as 1 when you add it.

### 3. Decide after each phase

```python
rate = errors / sent if sent else 0.0
...
if rate > ROLLBACK_THRESHOLD:
    return "ROLLED_BACK"
```

`if sent else 0.0` protects against dividing by zero, because v2 may receive no request at all. But notice the meaning: "no data" is treated as "no errors". In real life, no data is not good news.

`return` ends the function at once, so the later phases never run.

### 4. Make it repeatable

```python
rng = random.Random(seed)
```

A computer's random numbers come from a formula. The **seed** is its starting point. The same seed always gives the same numbers, so the same run can be repeated. The default is 42.

### 5. Run it

From this lesson's folder:

```bash
python solution/canary_deploy.py
```

```text
Phase 1: v1=95% v2=5%
  v2_requests=6 v2_error_rate=0.00%
Phase 2: v1=70% v2=30%
  v2_requests=30 v2_error_rate=0.00%
Phase 3: v1=0% v2=100%
  v2_requests=100 v2_error_rate=3.00%
OUTCOME: PROMOTED
```

The lab is finished at this point. But look at phase 1: **six** requests, no errors. Is that evidence?

### 6. Change nothing except the dice

Copy `solution/canary_deploy.py` to a practice folder, and save this next to it as `many.py`:

```python
from canary_deploy import rollout


def promoted(error_rate, requests, runs=2000):
    results = [rollout(seed, error_rate, requests) for seed in range(runs)]
    return results.count("PROMOTED") / runs


print("seed 0:", rollout(seed=0), " seed 1:", rollout(seed=1))
for error_rate, requests in [(0.02, 100), (0.02, 1000), (0.02, 3000), (0.10, 100)]:
    print(f"{error_rate:.0%} errors, {requests} requests: {promoted(error_rate, requests):.0%}")
```

```bash
python many.py
```

```text
seed 0: PROMOTED  seed 1: ROLLED_BACK
2% errors, 100 requests: 78%
2% errors, 1000 requests: 92%
2% errors, 3000 requests: 99%
10% errors, 100 requests: 1%
```

With seed 1, the same healthy v2 is rolled back. In phase 1 it got five requests, one failed, and the program read "20% errors".

### 7. Read the table

| True error rate of v2 | Requests per phase | Promoted | Verdict |
|---|---|---|---|
| 2% (healthy) | 100 | 78% | One good release in five is cancelled by chance |
| 2% (healthy) | 1,000 | 92% | Better |
| 2% (healthy) | 3,000 | 99% | Reliable |
| 10% (broken) | 100 | 1% | Almost always caught |

With 100 requests per phase, **about one healthy release in five is cancelled for no reason**. Of the 431 cancelled runs out of 2,000, 194 stopped in phase 1, 203 in phase 2 and only 34 in phase 3, the one phase with 100 requests for v2.

The last row looks comforting: the broken version is stopped. But phase 1 stops it less than half of the time. It is mostly caught later, when it already handles 30% or 100% of the traffic. A canary that works only in phase 3 has not protected anyone.

The fix is not a different percentage. It is **enough requests at each step**. The [tests](../../tests/test_serving.py) run a smaller version of this experiment every time.

## What went wrong for me

I have no failed attempt on record. The first run printed `OUTCOME: PROMOTED`. That was the problem: the seed was fixed at 42, so the program would print the same success for ever. I only learnt how fragile the rule is when I ran it with 2,000 different seeds for this page.

## Break it on purpose

Set `ROLLBACK_THRESHOLD = 1.0`, the original value, and call `rollout(v2_error_rate=0.5)`. Half of all requests fail, and the result is `PROMOTED`. In 2,000 runs, not one was stopped. A safety check that can never fire looks exactly like one that has nothing to report. **Always test that your alarm rings.**

## Common mistakes

| Mistake | Result |
|---|---|
| Planning percentages but not request counts | Decisions based on five requests |
| Trusting one run with one seed | You test the luck of one set of dice |
| Raising the threshold to stop false alarms | With 10% as the limit, 20% of broken releases were promoted in my simulation, instead of 1% |
| Treating "no traffic" as "no errors" | An unused version is promoted |

## In real projects

- **Set a minimum number of requests** before the rule may decide. Until then, wait.
- **Compare v2 with v1 at the same time**, not with a fixed number. If both fail at 8%, the cause is probably a shared one, such as the database.
- **Errors are not the only risk.** A model can answer every request with status 200 and be wrong. Watch the share of payments that it flags as well. If v1 flags 1% and v2 flags 9%, stop.
- **Use a tool for the real thing.** Argo Rollouts and Flagger shift traffic on Kubernetes, read the error rate from Prometheus and roll back on their own.

## Check your understanding

<details>
<summary>1. In phase 1, v2 got 5 requests and none failed. What do you know about its error rate?</summary>

Very little. A version that fails in 10% of cases would show the same clean result in 59% of trials.
</details>

<details>
<summary>2. Your service gets 200 requests an hour. How long should a 5% phase last if you want 500 requests on v2?</summary>

5% of 200 is 10 requests an hour, so 50 hours. With little traffic, use a larger first share, wait longer, or test with shadow traffic first.
</details>

<details>
<summary>3. Which is worse, a false alarm or a miss?</summary>

It depends on the cost. A false alarm delays a good release. A miss lets faulty code reach customers. For a payment system, most teams prefer false alarms.
</details>

## Exercises

1. Add a rule: with fewer than 50 requests on v2, continue sending instead of deciding. How does the table change?
2. Give each phase a different number of requests, so that v2 always gets at least 200. How many requests do you need in phase 1?
3. Simulate v1 as well, with 2% errors, and roll back only if v2 is clearly worse than v1.

## Summary

A canary release limits the damage of a bad version by starting small. But a small share of a small number is almost no evidence: with five requests, one error looks like 20%. Plan the number of requests, not only the percentages, and test your rule on many simulated releases.

**Next:** [Day 66](../day-66-production-stack/) puts the API, the gateway, Redis and monitoring together.
