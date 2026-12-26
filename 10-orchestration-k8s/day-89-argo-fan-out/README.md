# Day 89: Parallel Model Training with Argo `withParam` Fan-Out

**Time:** 45 minutes · **Tools:** Argo Workflows

## What you will learn

- What fan-out and fan-in mean
- How to run one step many times, with a different value each time
- What happens to the others when one parallel step fails
- How to check input values before you use them

## The problem

Your model has a setting called `n_estimators`: the number of decision trees it builds. Is 10 enough? Is 100 better? The only way to know is to train with each value and compare.

Doing this one after another wastes time, because the trainings do not need each other. The team wants a pipeline that takes a **list** of values, trains one model per value **at the same time**, and then picks the best one.

A draft exists. It has a template for training and one for choosing, but the main part does not connect them: `train` runs only once and gets no value, and the choosing step is never called.

You are done when a good list gives three green training steps followed by a green `pick-best`. You should also know what happens when one value in the list is nonsense.

## Theory

### Hyperparameters

A **hyperparameter** is a setting that you choose **before** training, such as the number of trees. The model does not learn it from the data. Trying many values is called a **sweep** ([Day 35](../../04-training/day-35-optuna-tuning/)).

### Fan-out and fan-in

- **Fan-out**: one step becomes many copies that run at the same time.
- **Fan-in**: one step waits for all the copies and combines their results.

A teacher who gives one exam question to each of three assistants is fanning out. Collecting the three answers and writing the final mark is fanning in.

```mermaid
flowchart LR
  L["estimators_list"] --> A["train 10"] & B["train 50"] & C["train 100"]
  A & B & C --> P["pick-best"]
```

### Loops in Argo

You could write three steps by hand. But then a list of 20 values needs 20 steps, and changing the list means changing the file. Argo has a loop instead:

- `withItems` takes a list that is written in the file.
- `withParam` takes a list from a **parameter**, so each run can bring its own list.

In each copy, `{{item}}` is replaced by one value from the list. It is like this Python loop, except that all rounds run at once:

```python
for item in ["10", "50", "100"]:
    train_variant(n_estimators=item)
```

Parameters are text, so the list is written as text too, in a format called **JSON**: `["10","50","100"]`.

### What happens when one copy fails?

Every copy is its own pod, so they do not disturb each other. If one fails, the others in the group continue to the end. But the **next group** starts only if the whole group succeeded. So one bad value costs you the final step.

Is that good? It depends. If the comparison must be complete, yes. If 99 results out of 100 are enough, you may want to allow failures. The important thing is to know which one you have.

## Step by step

You need the cluster from the [module introduction](../).

```bash
cd 10-orchestration-k8s/day-89-argo-fan-out
```

### 1. The list is a parameter

```yaml
arguments:
  parameters:
    - name: estimators_list
      value: '["10","50","100"]'
```

The single quotes outside protect the double quotes inside.

### 2. Fan out

```yaml
steps:
  - - name: train                 # group 1: one pod per list item
      template: train-variant
      arguments:
        parameters:
          - name: n_estimators
            value: "{{item}}"
      withParam: "{{workflow.parameters.estimators_list}}"
```

Two things are needed, and it is easy to forget the second:

- `withParam` says **how many** copies to make.
- `arguments` gives each copy **its own value**. Without this, `train-variant` does not get the input that it needs.

### 3. Fan in

```yaml
  - - name: pick-best             # group 2: starts after group 1 succeeds
      template: pick-best
```

Remember from [Day 87](../day-87-argo-quality-gate/): the outer list is sequential, the inner list is parallel. `- -` starts a new group. With only one dash, `pick-best` would be in the same group as `train`, and would run at the same time as the trainings.

### 4. The training step checks its input

```sh
N='{{inputs.parameters.n_estimators}}'
case "$N" in
  ''|*[!0-9]*)
    echo "[train] ERROR: n_estimators must be a positive integer, got: $N"
    exit 1
    ;;
esac
```

`case` compares a text with patterns. Read the pattern in pieces:

- `''` is an empty text.
- `|` means "or".
- `*[!0-9]*` is any text that contains a character that is **not** a digit.

If one of them matches, the step prints a clear message and ends with `exit 1`. Any number except 0 tells Argo that the step failed.

Full file: [`solution/train-parallel-variants.yaml`](solution/train-parallel-variants.yaml)

### 5. Save it and run it with a good list

```bash
kubectl apply -f solution/train-parallel-variants.yaml
argo submit -n argo --from workflowtemplate/train-parallel-variants \
  -p estimators_list='["10","50","100"]' --watch
```

You will see three training steps next to each other. Argo names them by position and value: `train(0:10)`, `train(1:50)`, `train(2:100)`. It counts from 0. Then `pick-best` runs, and the workflow is `Succeeded`.

### 6. Run it with a bad value

```bash
argo submit -n argo --from workflowtemplate/train-parallel-variants \
  -p estimators_list='["10","abc","100"]' --watch
```

I did not keep the output of these runs from the lab. But my tests run both lists on a real cluster, with this result for the bad one:

| Step | Status |
|---|---|
| `train(0:10)` | `Succeeded` |
| `train(1:abc)` | `Failed` |
| `train(2:100)` | `Succeeded` |
| `pick-best` | Never starts. It is not in the list of steps at all |
| The workflow | `Failed` |

Compare this with Day 87. There, `register` had the status `Skipped`, because Argo looked at its condition and said no. Here, `pick-best` has no status, because Argo never came to its group.

## Break it on purpose

The check says "must be a positive integer". Try the value `0`:

```bash
argo submit -n argo --from workflowtemplate/train-parallel-variants \
  -p estimators_list='["0"]' --watch
```

The check accepts it, because `0` contains only digits. The message promises more than the pattern tests. A better pattern also rejects anything that starts with a zero:

```sh
''|*[!0-9]*|0*)
```

Both patterns were tested in a shell. The old one accepts `10` and `0`, and rejects `abc`, `-5` and an empty text. The new one also rejects `0`. The solution file keeps the version from the lab.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| `withParam` without `{{item}}` in the arguments | The copies do not get their value | Pass `{{item}}` as an argument |
| `pick-best` in the same group | It runs before the trainings have finished | Start a new group with `- -` |
| A list that is not valid JSON, such as `[10,50,]` | The loop cannot start | Check the list, for example with `python3 -m json.tool` |
| Thinking that the good results are lost after a failure | You repeat work | Look at the status of each copy |

## In real projects

- **Set a limit on the number of copies.** `parallelism: 5` in the `spec` allows five pods at a time. Without it, a list with 500 values asks the cluster for 500 pods at once.
- **Let the reducer really compare.** This `pick-best` is a placeholder: it always prints `model-n100`. A real one reads the score of each copy, through output parameters or from MLflow.
- **Do not put parameters directly into shell code.** In step 4, the value is pasted into the script before it runs. Someone who may start the workflow could send a value that contains a quote and a command, and the shell would execute it. Pass the value as an environment variable instead; then it is only data.
- **Check the whole list first.** A small validation step before the fan-out finds the mistake before you pay for the trainings.

## Check your understanding

<details>
<summary>1. The list has 8 valid values. How many pods run in total?</summary>

Nine: one for each value, and one for `pick-best`.
</details>

<details>
<summary>2. One of the 8 trainings fails. How many models do you have, and does <code>pick-best</code> run?</summary>

Seven trainings succeed. `pick-best` does not run, and the workflow is `Failed`.
</details>

<details>
<summary>3. Why use <code>withParam</code> and not <code>withItems</code> here?</summary>

Because each run should be able to bring its own list, without a change to the template.
</details>

## Exercises

1. Correct the pattern so that `0` is rejected, and prove it with a run.
2. Add `parallelism: 1` to the `spec` and run a list with four values. What changes?
3. Pass `n_estimators` to the script through an environment variable. Look at `env` in the [Day 91 solution](../day-91-argo-mlflow-pipeline/solution/fraud-training-pipeline.yaml) for an example.

## Summary

`withParam` turns one step into many parallel copies, one for each item in a list. The next group waits for all of them. A bad value fails only its own copy, but that is enough to stop everything that comes after the group.

**Next:** [Day 90](../day-90-argo-cronworkflow/) starts a pipeline without anybody pressing a button.
