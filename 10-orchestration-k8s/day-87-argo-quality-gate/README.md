# Day 87: Pass Data Between Argo Steps with Output Parameters and Branching

**Time:** 45 minutes · **Tools:** Argo Workflows

## What you will learn

- How one step gives a small value to another
- How to run a step only when a condition is true
- How to reuse one pipeline with different settings
- Why a green workflow does not mean that your model was registered

## The problem

The team wants one training pipeline for everybody: train a model, evaluate it, and add it to the **model registry** (the shared list of approved models, [Day 25](../../03-mlflow/day-25-model-registry/)). But a weak model must not get in. The minimum score should be a setting, because a test environment may accept 0.5 while production wants 0.9.

A draft exists, and it has two gaps:

- `evaluate` calculates a score of 0.75 and writes it to a file inside its own container. Nobody else can see it.
- `register` always runs, whatever the score is.

You are done when the same pipeline, submitted twice, behaves differently: with a minimum of 0.99 it does **not** register the model, and with 0.5 it does.

## Theory

### Workflow and WorkflowTemplate

A `Workflow` is one run. A `WorkflowTemplate` is a saved pipeline that does nothing until somebody starts it. It is like the difference between a cake and a recipe.

The saved pipeline can have **parameters** with default values, like a Python function:

```python
def train_and_maybe_register(min_score="0.80"):
    ...
```

Each run can give its own value. You change the behaviour without changing the file.

### How values travel between steps

On [Day 86](../day-86-argo-dag-dependencies/) the steps shared a disk. For a single number, that is too much work, and Argo itself cannot use the number to make a decision.

An **output parameter** is a small text value that a step publishes. It works in three moves:

1. The step writes the value to a file inside its container.
2. The template says: "read this file and call the content `score`".
3. Other steps refer to it by name.

```mermaid
flowchart LR
  E["evaluate writes 0.75 to /tmp/score.txt"] --> O["output parameter: score"]
  O --> W{"score >= min_score?"}
  W -->|yes| R["register runs"]
  W -->|no| S["register is Skipped"]
```

Use output parameters for small things: a score, an ID, a path. Large files belong in a volume or in object storage.

### Expressions in double curly brackets

Before a step starts, Argo replaces the text between `{{` and `}}` with a real value.

| Expression | Meaning |
|---|---|
| `{{workflow.parameters.min_score}}` | A parameter of the whole run |
| `{{steps.evaluate.outputs.parameters.score}}` | The output `score` of the step called `evaluate` |
| `{{inputs.parameters.script}}` | An input of the current template |

Read the second one from left to right: among the *steps*, take *evaluate*, then its *outputs*, then the *parameters*, then *score*.

### Steps instead of a DAG

There are two ways to write the order. Yesterday we used `dag`. Today we use `steps`, which is a **list of lists**:

- The outer list runs one after another.
- Everything inside one inner list runs at the same time.

That is why you see two dashes. `- -` means "start a new group, and here is its first step". A single `-` below it would add a second step to the **same** group.

### Gates

`when` puts a condition on a step. If the condition is false, the step gets the status `Skipped`.

This makes a **quality gate**: a check that decides whether the work may continue. `Skipped` is not a failure. The pipeline was asked to register only good models, and it did exactly that. This leads to the most important lesson of the day, in step 6.

## Step by step

You need the cluster from the [module introduction](../).

```bash
cd 10-orchestration-k8s/day-87-argo-quality-gate
```

### 1. Read the setting

```yaml
kind: WorkflowTemplate
metadata:
  name: train-and-maybe-register
  namespace: argo
spec:
  entrypoint: main
  arguments:
    parameters:
      - name: min_score
        value: "0.80"
```

It uses `name`, not `generateName`, because a saved pipeline needs a fixed name. The value is in quotes because Argo parameters are text.

### 2. Publish the score

```yaml
- name: evaluate
  script:
    image: alpine:3.19
    command: [sh]
    source: |
      echo "0.75" > /tmp/score.txt
  outputs:
    parameters:
      - name: score
        valueFrom:
          path: /tmp/score.txt
```

- `script` is like `container`, but you write a small program in `source`. The `|` keeps the line breaks.
- `outputs` was the first missing piece. `valueFrom.path` is the file to read when the step ends.

The score is a fixed number. We are learning how the value travels, not how to train a model.

### 3. Add the gate

```yaml
- - name: register
    template: register
    when: "{{steps.evaluate.outputs.parameters.score}} >= {{workflow.parameters.min_score}}"
```

This was the second missing piece. Argo first replaces both expressions, which gives for example `0.75 >= 0.99`. Then it decides whether that is true.

Full file: [`solution/train-and-maybe-register.yaml`](solution/train-and-maybe-register.yaml)

### 4. Save the template in the cluster

```bash
argo lint --offline solution/train-and-maybe-register.yaml
kubectl apply -f solution/train-and-maybe-register.yaml
kubectl get workflowtemplates -n argo
```

This time `kubectl apply` works, because the object has a fixed name. Nothing runs yet.

### 5. Start it twice

```bash
argo submit -n argo --from workflowtemplate/train-and-maybe-register -p min_score=0.99 --watch
argo submit -n argo --from workflowtemplate/train-and-maybe-register -p min_score=0.5 --watch
```

- `--from` starts a run from a saved template.
- `-p` sets a parameter for this run only.

Behind the scenes, this creates a normal `Workflow` that points to the template. You could write it yourself, and my tests do:

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Workflow
metadata:
  generateName: train-and-maybe-register-
  namespace: argo
spec:
  workflowTemplateRef:
    name: train-and-maybe-register
  arguments:
    parameters:
      - name: min_score
        value: "0.99"
```

### 6. Compare the results

These are the results on a real cluster:

| `min_score` | Status of the workflow | Status of `register` |
|---|---|---|
| `0.99` | `Succeeded` | `Skipped` |
| `0.5` | `Succeeded` | `Succeeded` |
| `0.75` (equal to the score) | `Succeeded` | `Succeeded` |

Look at the middle column. **All three are green.** In the first run no model was registered, and the overall status does not tell you.

To see the truth, ask for the status of every step:

```bash
kubectl get workflow -n argo <name> \
  -o jsonpath='{range .status.nodes.*}{.displayName}{"\t"}{.phase}{"\n"}{end}'
```

- `-o jsonpath=...` prints only the parts you ask for, not the whole object.
- `range ... end` is a loop over all nodes. In Argo, a **node** is one box in the graph of the workflow. (It is not a computer here. The word has two meanings.)
- `phase` is the status of that box, and `\t` and `\n` are a tab and a new line.

`argo get -n argo <name>` shows the same information in a friendlier form.

The last row shows something else to check in every gate: what happens **exactly** at the limit. We wrote `>=`, so 0.75 passes. With `>` it would not.

## Break it on purpose

Remove the whole `outputs` block from a copy of the file, and lint the copy:

```text
✖ in "train-and-maybe-register" (WorkflowTemplate): templates.main.steps failed to resolve {{steps.evaluate.outputs.parameters.score}}
```

On Day 86 the linter could not see the mistake. Here it can, because one part of the file refers to a name that does not exist. Linters are good at broken references. They cannot know what you intended.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Writing the score to the log only | Other steps cannot use it | Write a file and declare an output parameter |
| Using `steps.` inside a `dag` | The name cannot be found | In a DAG, write `tasks.` |
| Reading "Succeeded" as "registered" | You believe that a model was released | Check the status of `register` |
| Not testing the limit itself | Surprises when the score is equal | Decide between `>=` and `>`, and test it |

## In real projects

- **Make a blocked model visible.** Send a message or write a record when the gate says no. A pipeline that skips quietly for three weeks looks exactly like a healthy one.
- **Compare with the model in production**, not only with a fixed number. A score of 0.81 passes a limit of 0.80, but it is bad news if the current model has 0.90.
- **Log the score and the limit together.** Later, someone will ask why a model was accepted.
- **Keep the strict value as the default.** Here the default is 0.80, so our model with 0.75 is blocked unless someone lowers the limit on purpose.

## Check your understanding

<details>
<summary>1. You submit the template without <code>-p</code>. Is the model registered?</summary>

No. The default limit is 0.80 and the score is 0.75, so `register` is skipped.
</details>

<details>
<summary>2. The workflow is green. Which command tells you whether a model was registered?</summary>

One that shows the steps, such as `argo get`. The status of the workflow alone is not enough.
</details>

<details>
<summary>3. When should you use an output parameter, and when a shared volume?</summary>

An output parameter is for small text values, and Argo can use it in conditions. A volume is for files.
</details>

## Exercises

1. Add a step `notify` that runs only when the model was **rejected**. (Hint: a second `when` with `<`, in the same group as `register`.)
2. Rewrite `main` as a `dag`. Which part of the expression in `when` must change?
3. Make `evaluate` publish a second output called `samples`, and print it in `register`.

## Summary

A step publishes a small value by writing a file and declaring an output parameter. Another step can use that value in a `when` condition, which gives you a quality gate. A skipped step leaves the workflow green, so always look at the step itself.

**Next:** [Day 88](../day-88-prefect-missing-task/) looks at a different orchestrator, and at a step that ran without leaving a trace.
