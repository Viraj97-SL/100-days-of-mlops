# Day 85: Submit Your First Argo Workflow

**Time:** 45 minutes · **Tools:** Kubernetes, Argo Workflows

## What you will learn

- Why teams use an orchestrator instead of a script
- What clusters, nodes, pods and namespaces are
- How to read a Kubernetes YAML file
- How to submit a workflow, watch it and read its logs

## The problem

Your team has a new Kubernetes cluster with Argo Workflows installed. Nobody has run anything on it yet. Before anyone moves the real training pipeline there, the team wants proof that the path works from start to finish: can a person describe a step in a file, hand it to the cluster, and see it succeed?

So the step itself can be tiny. It prints "Starting model training...", waits two seconds and prints "Training complete.". There is no real model.

You are done when the cluster lists your workflow with the status `Succeeded`, and you can read those two lines in its logs.

## Theory

### Why not a script?

Imagine a file `train.sh` that prepares data, trains, and evaluates. It works, until you ask:

- What if the laptop is closed at night?
- What if step 3 fails? Do I repeat steps 1 and 2?
- Can two steps run at the same time, on different computers?
- Who can see yesterday's result?

A tool that answers these questions is an **orchestrator**. It starts each step, in order, on a computer with free space. It also records what happened. Think of a conductor: the conductor plays no instrument, but tells each player when to start.

Argo Workflows is an orchestrator that runs on Kubernetes. So we need to understand Kubernetes first.

### From containers to Kubernetes

A **container** is a program packed together with everything it needs ([Day 50](../../06-docker/day-50-training-image/)). `docker run` starts one on **your** computer. With 200 containers and 10 computers, someone must decide what runs where, and restart what crashes. That is the job of **Kubernetes**.

| Word | Meaning |
|---|---|
| **Cluster** | A group of computers managed as one |
| **Node** | One computer in the cluster |
| **Pod** | The smallest thing Kubernetes runs: one or more containers that are started together and share a network address |
| **Namespace** | A named area in the cluster, like a folder, to keep teams or tools apart |

You never tell Kubernetes "run this on computer 7". You hand it a pod, and it chooses the node.

### You describe, Kubernetes does

With `docker run`, you give an **order**: do this now. With Kubernetes, you describe a **result**: "this should exist". You write it in a file called a **manifest**. The cluster stores your description, which is called the **desired state**. Programs called **controllers** then compare it with reality, again and again, and act on the difference.

A thermostat works the same way. You do not say "turn on the heating for ten minutes". You say "21 degrees", and it does what is necessary.

This explains something that surprises beginners: `kubectl create` returns at once, before your work is done. It means "your wish was saved", not "your job has finished".

### What Argo adds

Kubernetes does not know what a "pipeline" is. Argo teaches it a new type of object, the `Workflow`, and adds a controller that looks after them.

```mermaid
flowchart LR
  Y["your YAML file"] -->|kubectl| K["Kubernetes API"]
  K --> C["Argo workflow controller"]
  C -->|"creates one pod per step"| P["pod: train-step"]
  P -->|"result"| C
```

A workflow is a list of **templates**. A template describes one kind of step, like a function in Python: writing it does not run it. The **entrypoint** names the template to run first, like the call to `main()` at the end of a script.

### YAML in one minute

Manifests are written in **YAML**, a text format for structured data.

- `key: value` stores one value.
- **Spaces have meaning.** Things that are indented belong to the line above. Never use tabs.
- A line that starts with `- ` is one item in a list.

## Step by step

You need the cluster from the [module introduction](../). Then go to this day's folder:

```bash
cd 10-orchestration-k8s/day-85-first-argo-workflow
```

### 1. Read the manifest

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Workflow
metadata:
  generateName: fraud-train-
  namespace: argo
```

Almost every Kubernetes object starts with these parts.

- `kind` is the type of object, and `apiVersion` says who defined that type and in which version. Here it is Argo's own type.
- `metadata` holds its name and place. `generateName` means "add a random ending", for example `fraud-train-x7k2p`. Every run gets its own name, so you can submit the same file many times.

```yaml
spec:
  entrypoint: train-step
  templates:
    - name: train-step
      container:
        image: alpine:3.19
        command: [sh, -c]
        args: ["echo 'Starting model training...'; sleep 2; echo 'Training complete.'"]
```

- `spec` is the description of what you want.
- `entrypoint: train-step` must match the name of a template in the list below it.
- `image` is the container image. Alpine is a very small Linux.
- `command: [sh, -c]` starts a shell and tells it to run the text in `args`.

The full file is [`solution/fraud-train.yaml`](solution/fraud-train.yaml).

### 2. Check the file before you send it

```bash
argo lint --offline solution/fraud-train.yaml
```

```text
✔ no linting errors found!
```

**Linting** means looking for mistakes without running anything. `--offline` means that it does not need a cluster.

### 3. Submit it

```bash
kubectl create -f solution/fraud-train.yaml
```

You will often see `kubectl apply` in guides. `apply` updates an object with a known name. Our file has only `generateName`, so there is no known name, and `apply` refuses it. Use `create`.

### 4. Watch it

```bash
kubectl get workflows -n argo --watch
```

- `get` lists objects of a type.
- `-n argo` chooses the namespace. Without it, kubectl looks in the one called `default` and finds nothing.
- `--watch` keeps the list open and prints each change. Stop it with Ctrl+C.

The status goes from `Pending` (waiting for a node or an image) to `Running` and then to `Succeeded`.

### 5. Read the logs

```bash
argo logs -n argo @latest
```

`@latest` means the newest workflow. You should see the two lines from the script. The same with kubectl looks like this; replace `<name>` with the name from step 4:

```bash
kubectl logs -n argo -l workflows.argoproj.io/workflow=<name> -c main
```

- `-l` selects pods by **label**. A label is a small tag on an object. Argo puts the workflow's name on every pod it creates.
- `-c main` chooses the container. Argo adds helper containers to each pod. Yours is always called `main`.

### 6. See the whole story

```bash
argo get -n argo @latest
```

This shows the workflow, its steps and their times. These four commands (`lint`, `create`, `get`, `logs`) are most of what you need in this module.

## What went wrong for me

In the lab I used Argo's web page: **+ Submit New Workflow**, then **Edit using full workflow options**. The editor was not empty. It held a complete workflow with a random name (`wonderful-dragon`) and a template called `argosay`.

It was not my task and not an error. It is Argo's own sample, which prints "hello argo". If you press **Create** at that point, it runs and turns green, and you have tested somebody else's example. Delete everything in the editor, then paste your own manifest.

The editor can also show JSON instead of YAML. They describe the same data in two notations, but you must paste the one that the editor expects.

## Break it on purpose

Change `entrypoint: train-step` to `entrypoint: train` in a copy of the file, and lint it:

```text
✖ in "fraud-train-" (Workflow): template name 'train' undefined
```

The entrypoint points to a template that does not exist. Many errors in this module are of this kind: two names that should match, and do not.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Forgetting `-n argo` | "No resources found in default namespace" | Add the namespace |
| `kubectl apply` with `generateName` | It is refused | Use `kubectl create` |
| Tabs or wrong indentation | The YAML is invalid, or means something else | Use spaces, and lint the file |
| A typing error in the image name | The step stays in `Pending` | `kubectl describe pod` shows why the image cannot be downloaded |

## In real projects

- **Keep manifests in Git.** A workflow typed into a web page has no history and no review.
- **Use a fixed image version**, such as `alpine:3.19`, never `latest`. Otherwise the same file can behave differently tomorrow.
- **Delete old runs automatically.** Finished workflows stay in the cluster until something removes them. `ttlStrategy` does this after a time you choose.

## Check your understanding

<details>
<summary>1. <code>kubectl create</code> printed "created". Has your training finished?</summary>

No. The cluster has saved your description. The controller still has to start the pod, and the pod has to run. Check the status of the workflow.
</details>

<details>
<summary>2. What is the difference between a template and the entrypoint?</summary>

A template describes a step. The entrypoint says which template to start with. A template that nothing calls never runs.
</details>

<details>
<summary>3. You submit the same file three times. What do you have?</summary>

Three workflows with different names, because `generateName` adds a random ending each time.
</details>

## Exercises

1. Change the script so that it ends with `exit 1`. Submit it, find the failed step with `argo get`, and read its logs.
2. Add a second template, but do not mention it anywhere else. Does it run?
3. Set the image to `alpine:does-not-exist`. Which status do you see, and what does `kubectl describe pod` say?

## Summary

An orchestrator runs steps for you and records what happened. In Kubernetes you describe what you want in a manifest, and controllers make it real. An Argo workflow is a list of templates plus an entrypoint, and each step runs in its own pod.

**Next:** [Day 86](../day-86-argo-dag-dependencies/) puts three steps in the right order.
