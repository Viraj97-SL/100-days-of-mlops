# Day 86: Fix a Broken Argo DAG Dependency Chain

**Time:** 40 minutes · **Tools:** Argo Workflows

## What you will learn

- What a DAG is, and why pipelines are drawn as one
- When Argo starts a step
- How steps in different pods share files
- What a race condition is, and why waiting is not a fix

## The problem

The team has a training pipeline with three steps:

1. `data-prep` writes a data file.
2. `train` reads the data and writes the model file, `model.pkl`.
3. `evaluate` reads the model file.

It runs on every push, and it is always red. The step that fails is `evaluate`. It says that `model.pkl` does not exist, although `train` clearly writes it.

Nothing is wrong inside any of the steps. Your job is to find out why `evaluate` cannot see the model, fix it, and get a run in which all three steps are green.

## Theory

### A pipeline is a graph

Some steps need the result of another step. We call that a **dependency**: `train` depends on `data-prep`. Draw every step as a box and every dependency as an arrow, and you have a **DAG**, a *directed acyclic graph*:

- **Graph**: boxes joined by lines.
- **Directed**: the lines have a direction. Data flows one way.
- **Acyclic**: there are no circles. If A waits for B and B waits for A, nothing can ever start.

A recipe is a DAG. You can chop onions and boil water at the same time, but you cannot serve before you cook.

### When does a step start?

This one rule explains the whole lesson:

> Argo starts a task **as soon as all of its dependencies have succeeded**. A task with no dependencies starts immediately.

The order of the lines in the file does not matter. Argo does not read your file from top to bottom like a script. It also cannot guess that `evaluate` needs a file from `train`, because it never looks inside your commands. If you do not write the dependency down, it does not exist.

### Race conditions

Without the dependency, `evaluate` and `train` run at the same time. The result depends on which is faster. That is a **race condition**.

This bug is dangerous because it does not always show itself. Imagine that `train` takes one second, and that `evaluate` takes five seconds to start because its image is large. Everything passes. Then one day the training data grows, and the "stable" pipeline breaks.

Adding `sleep 30` to `evaluate` would hide the problem, not solve it. You would be guessing how long training takes. A dependency is a fact, not a guess.

### Sharing files between steps

Every step runs in its own pod, and every pod has its own disk. When the pod ends, that disk is gone. So how can `evaluate` read a file that `train` wrote?

Through a **volume**: a disk that exists outside the pod. You **mount** it, which means that you make it appear as a folder inside each container.

| Word | Meaning |
|---|---|
| **PersistentVolume** | A piece of real storage in the cluster |
| **PersistentVolumeClaim** (PVC) | A request: "I need 64 MB of storage". Kubernetes finds or creates a volume for it |
| **`volumeClaimTemplates`** | Argo creates a new claim for **each run**, so two runs never mix their files |

A claim also names an **access mode**:

| Mode | Who can mount it for writing |
|---|---|
| `ReadWriteOnce` | One **node** at a time. Several pods can share it if they are on the same node |
| `ReadWriteMany` | Many nodes at once. Needs network storage that supports it |

The name `ReadWriteOnce` makes people think "one pod". It is one node. On our kind cluster there is only one node, so all three pods can use the disk.

Notice what a volume does **not** do: it does not create an order. A shared disk lets `evaluate` see the model, but only if the model is already there.

## Step by step

You need the cluster from the [module introduction](../).

```bash
cd 10-orchestration-k8s/day-86-argo-dag-dependencies
```

### 1. Make the broken version

The solution file marks the line that was missing. Remove it to get the bug back:

```bash
sed '/# was missing/d' solution/training-workflow.yaml > /tmp/broken.yaml
```

`sed '/text/d'` prints a file without the lines that contain the text. The original file is not changed.

### 2. Ask the linter

```bash
argo lint --offline /tmp/broken.yaml
```

```text
✔ no linting errors found!
```

The linter is happy. A task without dependencies is allowed, and often correct. Only you know that this one needs to wait.

### 3. Run it and watch it fail

```bash
argo submit -n argo /tmp/broken.yaml --watch
```

`argo submit` creates the workflow, and `--watch` shows the steps while they run. In my tests on a real cluster, this version ends as `Failed`, and the step that fails is `evaluate`.

### 4. Find the cause

```bash
argo get -n argo @latest
argo logs -n argo @latest
```

Look at two things: the error in the logs (the file does not exist), and the time at which each step **started**. `evaluate` did not wait for `train`. You may even see that `train` never started: when one task of a DAG fails, Argo by default starts no new ones.

This is a useful habit. When a file is missing, do not ask only "is the path right?". Ask "had the step that writes it finished?".

### 5. Read the fix

```yaml
dag:
  tasks:
    - name: data-prep
      template: step
    - name: train
      template: step
      dependencies: [data-prep]
    - name: evaluate
      template: step
      dependencies: [train] # was missing
```

I have left out the `arguments` here. `dependencies` is a list, so a task can wait for several others.

```mermaid
flowchart LR
  subgraph Fixed
    A["data-prep"] --> B["train"] --> C["evaluate"]
  end
  subgraph Broken
    D["data-prep"] --> E["train"]
    F["evaluate (starts at once)"]
  end
```

### 6. Read the rest of the file

The disk is requested once, for the whole workflow:

```yaml
volumeClaimTemplates:
  - metadata:
      name: workdir
    spec:
      accessModes: ["ReadWriteOnce"]
      resources:
        requests:
          storage: 64Mi
```

The step uses it, and takes its script as a parameter:

```yaml
- name: step
  inputs:
    parameters:
      - name: script
  container:
    image: alpine:3.19
    command: [sh, -c]
    args: ["{{inputs.parameters.script}}"]
    volumeMounts:
      - name: workdir
        mountPath: /workdir
```

- `volumeMounts` makes the disk called `workdir` appear as the folder `/workdir`.
- `inputs.parameters` is like an argument of a function. Text in double curly brackets is replaced by the value.

The lab had three separate templates, one per step, that were nearly the same. In my version here, one template is used three times with a different script. This is shorter, but the behaviour is the same.

Full file: [`solution/training-workflow.yaml`](solution/training-workflow.yaml)

### 7. Run the fixed version

```bash
argo submit -n argo solution/training-workflow.yaml --watch
```

This time the steps run one after another, and the workflow ends as `Succeeded`. In the lab, my list then showed both runs:

```text
NAME                      STATUS      AGE     MESSAGE
training-pipeline-m7d9v   Succeeded   89s
training-pipeline-qsz5h   Failed      9m36s
```

The failed run stays in the list. That is right: the history is a record of what happened. You repair a run by submitting a new one.

## What went wrong for me

When I opened the editor on Argo's web page, it again held the `argosay` sample from [Day 85](../day-85-first-argo-workflow/), not my broken pipeline. The editor for a **new** workflow does not know which old run you were looking at. I had to print the pipeline's own file in the terminal, copy it, and replace everything in the editor.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Thinking the order in the file matters | Steps start together | Write `dependencies` |
| Fixing a race with `sleep` | It works until the timing changes | Declare the dependency |
| Forgetting `volumeMounts` in one step | That step writes to its own disk, and the file is lost | Mount the volume in every step that shares files |
| Adding dependencies that are not needed | A slow pipeline | Let independent steps run in parallel |

## In real projects

- **Use object storage for large or important files.** A `ReadWriteOnce` disk ties all steps to one node. Argo can pass files between steps through a store such as S3, as "artifacts".
- **Prefer to pass data through the graph.** If `evaluate` takes the output of `train` as its input, the order follows from the data and nobody can forget it. [Day 87](../day-87-argo-quality-gate/) does this with small values.
- **Clean up after failed runs.** By default, Argo deletes the claimed disk when the workflow **succeeds**. After a failure the disk stays, which helps with debugging, but it uses space until you delete the workflow.

## Check your understanding

<details>
<summary>1. You move <code>evaluate</code> to the top of the file, but keep its dependency on <code>train</code>. What changes?</summary>

Nothing. Only `dependencies` decides the order.
</details>

<details>
<summary>2. The disk was shared in the broken version too. Why did it not help?</summary>

A shared disk decides **where** files are, not **when** they are written. `evaluate` looked in the right place too early.
</details>

<details>
<summary>3. Two steps both need the cleaned data, but not each other. What should their dependencies be?</summary>

Both should have `dependencies: [data-prep]`. They then run at the same time after it.
</details>

## Exercises

1. Add a step `report` that depends on both `train` and `evaluate`, and prints a message.
2. Add a step `check-data` that needs only `data-prep`. Use `argo get` to show that it runs at the same time as `train`.
3. Make a circle: let `data-prep` depend on `evaluate`. What does `argo lint --offline` say?

## Summary

A DAG describes which step needs which. Argo starts a step as soon as its declared dependencies have succeeded, so a missing dependency becomes a race. Declare the order; never hide the race with a delay.

**Next:** [Day 87](../day-87-argo-quality-gate/) passes a score between steps and uses it to make a decision.
