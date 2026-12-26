# Day 72: Configure a Grafana Contact Point and Notification Policy

**Time:** 50 minutes · **Tools:** Grafana Alerting

## What you will learn

- The path from "a number is bad" to "a phone rings"
- What a webhook is
- How contact points, labels and policies work together
- Why a perfect alert can still reach nobody
- How too many alerts make monitoring useless

## The problem

On Day 70 you built an alert. Accuracy falls, the rule turns red in Grafana, and it is Saturday night. Nobody is looking at Grafana.

The team wants this:

- **Serious** alerts go straight to the engineer on call.
- Everything else goes to a quieter place, to be read on Monday.

You are done when an alert with the label `severity=high` arrives at the on-call address, other alerts arrive somewhere else, and you have **seen** the message arrive.

## Theory

### Three questions, three settings

| Question | Setting in Grafana |
|---|---|
| *When* is something wrong? | Alert rule |
| *Where* can we send messages? | Contact point |
| *Which* alerts go *where*? | Notification policy |

```mermaid
flowchart LR
  R["Alert rule<br/>label severity=high"] --> P{"Notification policy"}
  P -->|"severity = high"| O["Contact point: on-call"]
  P -->|"everything else"| L["Contact point: low-priority"]
```

Compare it with a post office. The alert rule writes a letter and puts a label on it. The policy is the sorting desk, which reads only the label. The contact points are the delivery addresses.

Why not write the address directly into the rule? With fifty rules, a change of phone number would mean fifty edits. With a policy, you change one place. Grafana does let you choose a contact point directly in a rule. That is fine for a few rules, but that rule then goes around your policies.

### What a webhook is

A contact point has a type: email, Slack, PagerDuty and many others. The most general type is a **webhook**: when something happens, Grafana sends an HTTP request with the details to a web address that you choose. The program behind that address can do anything with it.

Our stack has a small one, `webhook-sink`. It remembers everything it receives and shows it at `http://localhost:5001`. That way you can test without disturbing anybody.

### Labels decide the route

An alert rule carries **labels**: short name and value pairs such as `severity=high` or `team=fraud`. A policy has **matchers**, which are conditions on those labels.

Policies form a tree. The top one is the **default policy**, and it takes everything. Below it are routes with matchers. An alert walks down the tree: if a route matches, it goes there; if none matches, it stays with the default.

This leads to the most important warning of this lesson. If you forget the `severity` label, or write `Severity` or `critical`, **no error appears**. The alert still fires, still looks red, and is quietly delivered to the default address. The engineer on call sleeps on.

### Grouping

If a database fails, thirty alerts may fire within a minute. Thirty messages do not help. Grafana collects alerts that belong together into one message. Three times control this:

| Setting | Meaning |
|---|---|
| `group_wait` | How long to wait for more alerts before the first message |
| `group_interval` | How long to wait before sending news about the same group |
| `repeat_interval` | How long before reminding you of a problem that is still there |

The stack uses a `group_wait` of 5 seconds, so that you do not wait long while practising.

### Alert fatigue

If a phone rings ten times a night for nothing, people turn it off, or answer without thinking. This is **alert fatigue**, and it is how real problems get missed on systems that had an alert for them.

Before an alert may wake somebody, it should pass this test:

- Does it matter to customers **now**?
- Can the person **do** something about it?
- Can it **not** wait until morning?

Three times yes: `severity=high`. Otherwise, a message for the next working day, or only a chart. "Drift is 0.21" is worth a look on Monday. "Accuracy has been below 0.80 for ten minutes" may be worth a call.

## Step by step

### 1. Create the contact points

Use the empty Grafana copy from the [module introduction](../README.md#two-ways-to-learn-by-file-and-by-hand), with the data source from Day 67 and the alert from Day 70.

1. Go to **Alerting** and open **Contact points**.
2. Add a contact point named `on-call`, type **Webhook**, URL `http://webhook-sink:5000/hook`.
3. Use the **Test** button if it is offered. Then open `http://localhost:5001` and look for the message.
4. Save.
5. Add a second one named `low-priority` with the URL `http://webhook-sink:5000/low-priority`.

The port is **5000**, although your browser uses 5001. Grafana is inside the Docker network, where the sink listens on 5000. Port 5001 exists only on your computer. This is the same idea as on [Day 67](../day-67-grafana-data-source/).

### 2. Create the route

1. Open the **Notification policies** tab.
2. Edit the **Default policy** and choose `low-priority`.
3. On the row of the default policy, click **Add route** (some versions say **New nested policy** or **New notification policy**).
4. In the matching labels, enter `severity` in the first box, keep `=` in the middle, and enter `high` in the last box.
5. Choose the contact point `on-call`. Leave the other settings alone.
6. Save. The default policy now shows one route.

### 3. Check the rule

Open your alert rule. It needs the label `severity` = `high`, and it must be set to use the notification policy, not a contact point chosen directly.

### 4. Read the same thing as a file

In [`alerts.yml`](../stack/grafana/alerting/alerts.yml), below the rule from Day 70:

```yaml
contactPoints:
  - orgId: 1
    name: on-call
    receivers:
      - uid: on-call-webhook
        type: webhook
        settings:
          url: http://webhook-sink:5000/hook
  - orgId: 1
    name: low-priority
    receivers:
      - uid: low-priority-webhook
        type: webhook
        settings:
          url: http://webhook-sink:5000/low-priority

policies:
  - orgId: 1
    receiver: low-priority # everything that no route below matches
    group_wait: 5s
    routes:
      - receiver: on-call
        object_matchers:
          - [severity, "=", high]
```

- `orgId: 1` is Grafana's first organisation. A new installation has only that one.
- `receivers` is a list, so one contact point can send to several places at once.
- `receiver` in a policy must be the exact **name** of a contact point.
- `object_matchers` holds conditions with three parts: label, comparison, value.

### 5. Send a real alert through

Stop the copy, start the original stack, and lower the accuracy:

```bash
ACCURACY=0.60 docker compose up -d metric-emitter
```

Give it up to two minutes. The average must fall, then comes the pending period, then the group wait. Then ask the sink:

```bash
curl -s localhost:5001 | python3 -m json.tool
```

These are the parts to look for. The real message contains more fields:

```json
[
  {
    "channel": "hook",
    "alerts": [
      {
        "status": "firing",
        "labels": { "severity": "high" }
      }
    ]
  }
]
```

`channel` is the last part of the address that Grafana called. `hook` means that it came through `on-call`. The project's tests do exactly this, and they also check that nothing arrives while accuracy is healthy.

Now recover:

```bash
docker compose up -d metric-emitter
```

By default Grafana also sends a message with the status `resolved` later on. That tells people that they can stop looking.

## What went wrong for me

**I got stuck in the form for the route.** I had the contact point, but I did not understand the next page: which button, and what goes into which box. The missing idea was that the three small boxes form one sentence: `severity` `=` `high`. The contact point below completes it: "if severity is high, then send to on-call".

**A name that no longer exists stopped Grafana.** While rebuilding this stack, the default policy first named `grafana-default-email`, which older versions of Grafana created for you. Recent versions do not, and Grafana refused to start:

```text
receiver 'grafana-default-email' does not exist
```

The fix was to define our own `low-priority` contact point and name that one. The lesson is to define everything that you refer to, and not to rely on something that happened to be there. In this case the mistake was at least loud.

## Break it on purpose

The label mistake is silent, so see it once. In a **copy** of the stack, change `severity: high` to `severity: critical` in the rule's `labels`, but leave the policy alone. Start it with `ACCURACY=0.60 docker compose up -d --build`.

The rule fires and looks perfect in Grafana. At `http://localhost:5001`, the `channel` should now be `low-priority`. The engineer on call never hears about it.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| The label is missing or spelled differently | The alert goes to the default address, without an error | Test with a real alert |
| `localhost:5001` as the webhook address | Grafana calls itself | Use `webhook-sink:5000` |
| A contact point without a policy or rule that uses it | It never receives anything | Create the route |
| The default policy leads nowhere | Unmatched alerts disappear | Send it to a place that somebody reads |
| Everything is `high` | People stop reacting | Use the three questions above |

## In real projects

- **Test the whole path regularly.** Phone numbers change and tokens expire. A test alert once a month finds out.
- **Agree on the list of severities** and write it down. Two or three levels are enough.
- **Keep keys out of the file.** Real contact points need tokens. Load them from environment variables or a secrets tool.
- **Watch the watcher.** If Grafana itself is down, it cannot tell you. Use a small outside check that expects a regular sign of life.
- **Use silences for planned work**, with an end time. Do not delete the rule.

## Check your understanding

<details>
<summary>1. An alert is firing in Grafana, but the on-call engineer received nothing. Where do you look first?</summary>

At the labels of the alert, and then at the policy that should match them. Compare them letter by letter. After that, test the contact point.
</details>

<details>
<summary>2. Why should the default policy have an address that somebody reads?</summary>

Because that is where every alert with a wrong or missing label ends up. It is your safety net.
</details>

<details>
<summary>3. The on-call team changes from one chat service to another. What do you edit?</summary>

One contact point. The rules and the policy stay the same, because they only use its name.
</details>

## Exercises

1. Add a second route for the label `team=data` with its own contact point.
2. Create a rule for `data_drift_score > 0.2` with `severity=low`. Confirm that it arrives in the `low-priority` channel.
3. Choose five alerts from your own work, or invent them, and apply the three questions. How many may wake somebody?

## Summary

A rule says when, a contact point says where, and a policy connects them by label. A wrong label raises no error, so the only proof is a message that arrived. Wake people only for things that matter now and that they can act on.

**Next:** [Day 73](../day-73-champion-challenger/). The alert came, the model was retrained. Is the new one better?
