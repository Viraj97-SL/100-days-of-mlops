# Day 91: Production ML Pipeline with Argo Workflows and MLflow on Kubernetes

**Time:** 75 minutes · **Tools:** Argo Workflows, MLflow, Kubernetes DNS

## What you will learn

- How a schedule, a pipeline and a model registry fit together
- How programs in a cluster find each other by name
- How to debug a system in which every file looks correct
- What a linter can find, and what only a real run can show

## The problem

This is the first production release of the fraud pipeline. It has three parts:

- a pipeline (`fraud-training-pipeline`) that trains a model and registers it
- a schedule (`fraud-retraining`) that starts this pipeline every minute
- an MLflow server that keeps the registered models

All three exist in the cluster. But the list of models in MLflow is empty, manual runs do not succeed, and the schedule produces nothing useful.

There are **three separate mistakes**. When you only run the pipeline, they hide each other: you see the second after you have repaired the first.

You are done when one run goes through from start to finish, and MLflow shows version 1 of `fraud-detector`.

## Theory

### How the parts are connected

```mermaid
flowchart LR
  C["CronWorkflow: fraud-retraining"] -->|"template name"| W["WorkflowTemplate: fraud-training-pipeline"]
  W --> T["train"]
  T -->|"run_id"| R["register"]
  T -->|"address"| M["MLflow server"]
  R -->|"address"| M
```

Every arrow is a **reference**: one thing mentions another by name. The three mistakes are not inside the boxes. They are in the arrows. This is typical for larger systems. Each file is written by a different person, each file looks fine, and the names do not match.

### The run ID

MLflow records each training as a **run** and gives it a unique ID ([Day 21](../../03-mlflow/day-21-log-experiment/)). The model is stored in that run. To register the model, the second step must know the ID. So `train` publishes it as an output parameter ([Day 87](../day-87-argo-quality-gate/)), and `register` receives it.

### Names inside a cluster

A pod gets a new address each time it is created, so you cannot write its address in a file. Kubernetes solves this with a **Service**: a fixed name in front of one or more pods. (More about this on [Day 92](../day-92-k8s-service-targetport/).)

A system called **cluster DNS** turns that name into an address, like the contact list in a phone. The full name has a fixed form:

```text
mlflow.mlflow.svc.cluster.local
  |      |     |        |
service  |     |     ending of this cluster
     namespace |
        "this is a service"
```

The namespace is part of the name, because two teams may both have a service called `mlflow`. A pod in the **same** namespace may use the short name `mlflow`. A pod in another namespace must add the namespace. Our pipeline runs in `argo`, and MLflow runs in a namespace that is also called `mlflow`. So the name appears twice, and that is correct.

### Two kinds of checks

| Check | Finds | Does not find |
|---|---|---|
| **Static** (a linter reads the files) | Names that point to nothing **inside the files** | Whether something outside the files exists |
| **Runtime** (run it) | Almost everything | It costs time, and shows one mistake at a time |

## Step by step

You need the cluster from the [module introduction](../).

```bash
cd 10-orchestration-k8s/day-91-argo-mlflow-pipeline
```

### 1. Start an MLflow server

The lab had one already. For your cluster, I have added [`start/mlflow.yaml`](start/mlflow.yaml): a namespace, a server and a service. It is small and forgets everything when its pod is deleted, which is fine for practice.

```bash
kubectl apply -f start/mlflow.yaml
kubectl rollout status -n mlflow deploy/mlflow --timeout=180s
```

### 2. Create the broken release

These commands copy the solution and put the three mistakes back:

```bash
mkdir -p /tmp/day91
cp solution/*.yaml /tmp/day91/
cd /tmp/day91
sed -i.bak 's/outputs.parameters.run_id/outputs.parameters.runid/' fraud-training-pipeline.yaml
sed -i.bak 's/mlflow.mlflow.svc/mlflow.default.svc/' fraud-training-pipeline.yaml
sed -i.bak 's/name: fraud-training-pipeline/name: training-pipeline/' fraud-retraining.yaml
rm *.bak
```

`sed 's/old/new/'` replaces text, and `-i.bak` changes the file itself while it keeps a copy. Pretend that you have not seen the mistakes. In the lab I had to find them.

### 3. Collect the facts

In the lab, the objects were already in the cluster. So I asked the cluster what it had, instead of trusting a file:

```bash
kubectl get workflowtemplate fraud-training-pipeline -n argo -o yaml
kubectl get cronworkflow fraud-retraining -n argo -o yaml
kubectl get svc -A
```

- `-o yaml` prints the whole object.
- `svc` is short for services, and `-A` means "in all namespaces".

On your laptop the first two are not in the cluster yet, so read your files. The third command works for you too. This is a part of my output:

```text
NAMESPACE     NAME          TYPE        CLUSTER-IP      PORT(S)
argo          argo-server   ClusterIP   10.96.213.113   2746/TCP
mlflow        mlflow        ClusterIP   10.96.2.184     5000/TCP
```

Now follow every arrow in the diagram. For each one, compare **the name that is used** with **the name that exists**.

### 4. Bug 1: a name without its underscore

```bash
argo lint --offline .
```

```text
✖ in "fraud-training-pipeline" (WorkflowTemplate): templates.main.steps failed to resolve {{steps.train.outputs.parameters.runid}}
```

"Failed to resolve" means "I looked for this name and did not find it". Look at what `train` publishes:

```yaml
outputs:
  parameters:
    - name: run_id
      valueFrom:
        path: /tmp/run_id
```

It is `run_id`, not `runid`. Correct the reference in the `register` step:

```yaml
value: '{{steps.train.outputs.parameters.run_id}}'
```

### 5. Bug 3: a schedule for a pipeline that does not exist

The linter finds one more:

```text
✖ in "fraud-retraining" (CronWorkflow): couldn't find workflow template "training-pipeline" in namespace "argo"
```

(I have shortened this message.) `workflowTemplateRef` lets a schedule use a saved pipeline instead of a copy of its steps. The name must match exactly:

```yaml
workflowSpec:
  workflowTemplateRef:
    name: fraud-training-pipeline
```

Lint again. Both messages are gone, and the linter reports no errors. **There is still a bug.**

### 6. Bug 2: the right server in the wrong place

```yaml
env:
  - name: MLFLOW_TRACKING_URI
    value: http://mlflow.default.svc.cluster.local:5000
```

Read the name with the theory above: the service `mlflow` in the namespace `default`. But the table in step 3 says that MLflow is in the namespace `mlflow`.

`argo lint --offline` cannot find this. To the linter it is only a text, and it is a valid address. No tool that reads only the files can know where your server is.

If you want to see how it behaves, submit the pipeline before you repair it. In the lab, `train` did not fail quickly. It stayed in `Running`, which looks like normal work.

Why so long? A check made for this lesson, outside a cluster, ran one MLflow call with this address. (It used MLflow 3.19, which is newer than the version in the pipeline.) MLflow tried again and again without a word for **246 seconds**. Only then did it give up:

```text
Max retries exceeded ... Failed to resolve 'mlflow.default.svc.cluster.local'
```

So wait long enough, and the log does name the cause: this name does not exist. Now correct the address in **both** places, `train` and `register`:

```yaml
value: http://mlflow.mlflow.svc.cluster.local:5000
```

### 7. All three together

| # | Where | Broken | Fixed |
|---|---|---|---|
| 1 | Pipeline, `register` step | `{{steps.train.outputs.parameters.runid}}` | `{{steps.train.outputs.parameters.run_id}}` |
| 2 | Pipeline, `train` and `register` | `http://mlflow.default.svc.cluster.local:5000` | `http://mlflow.mlflow.svc.cluster.local:5000` |
| 3 | Schedule, `workflowTemplateRef.name` | `training-pipeline` | `fraud-training-pipeline` |

Compare your files with [`fraud-training-pipeline.yaml`](solution/fraud-training-pipeline.yaml) and [`fraud-retraining.yaml`](solution/fraud-retraining.yaml). I made my corrections on Argo's web page. These files are the manifests that I had printed before, with the same three changes.

### 8. What the Python code does

The `train` step, shortened:

```python
mlflow.set_tracking_uri(os.environ["MLFLOW_TRACKING_URI"])
mlflow.set_experiment("fraud-detector")
...
with mlflow.start_run() as run:
    mlflow.log_metric("f1_score", 0.82)
    mlflow.sklearn.log_model(model, artifact_path="model")
    with open("/tmp/run_id", "w") as f:
        f.write(run.info.run_id)
```

It reads the address from the environment, stores a model in a run, and writes the run's ID to the file that `outputs` reads. The model is a dummy, and the score of 0.82 is a fixed number. This pipeline tests the wiring, not the model.

The `register` step uses the ID to find the model:

```python
result = mlflow.register_model(f"runs:/{run_id}/model", "fraud-detector")
```

Before that, it checks that the ID is not empty, and stops with a clear message if it is.

### 9. Run it

```bash
kubectl apply -f fraud-training-pipeline.yaml
argo submit -n argo --from workflowtemplate/fraud-training-pipeline --watch
```

Be patient. Both steps first install Python packages with `pip install --quiet`. In the lab, this took 60 to 90 seconds and printed nothing.

Then look at the result in MLflow:

```bash
kubectl port-forward -n mlflow svc/mlflow 5001:5000
```

Open <http://localhost:5001> and choose **Models**. In the lab I found the run `silent-swan-389`, registered as `fraud-detector` version 1. My tests repeat this on a new cluster: the pipeline succeeds, and the registry contains version 1.

### 10. Turn on the schedule, then turn it off

```bash
kubectl apply -f fraud-retraining.yaml
kubectl get workflows -n argo -l workflows.argoproj.io/cron-workflow=fraud-retraining --watch
```

Because the steps are slow, a run can take longer than one minute. `concurrencyPolicy: Forbid` then skips a tick, as you saw on [Day 90](../day-90-argo-cronworkflow/). Each successful run adds a new version. Stop it when you have seen enough:

```bash
kubectl delete cronworkflow fraud-retraining -n argo
```

## What went wrong for me

**`Running` told me nothing.** After my first repair, `train` stayed in `Running`. The address was still wrong. Later, when everything was right, the step was also silent for more than a minute, because of `pip install --quiet`. The same picture had two different meanings.

**I read the logs of the wrong pod.** I used a command that took the newest pod in the namespace, and got this:

```text
error: container main is not valid for pod workflow-controller-7566c7c6bb-2q6mv
```

No workflow pod existed at that moment, so the "newest pod" was Argo's own controller. "Newest" is a guess. Choose pods by the name of the workflow instead:

```bash
kubectl logs -n argo -l workflows.argoproj.io/workflow=<name> -c main
```

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Using only the service name from another namespace | The name is not found | Add the namespace |
| Correcting the address in one step only | The other step has the same problem | Search the whole file |
| Trusting a clean lint | Wrong addresses remain | Also do one real run |
| Repairing on the web page only | The next `kubectl apply` of the old file brings the bug back | Change the file in Git |

## In real projects

- **Set a time limit.** With `activeDeadlineSeconds: 600`, a step that hangs becomes a failure after ten minutes. A clear failure is better than an endless `Running`.
- **Build an image with the packages inside.** Installing at every start is slow. It also breaks when the package index is not available, and it can give different versions on different days. See [Day 50](../../06-docker/day-50-training-image/).
- **Lint in CI.** This repository runs `argo lint --offline` on every push, so mistakes like 1 and 3 never reach the cluster.
- **Write shared values once.** The address appears in two places here, so it can be wrong in one of them. A workflow parameter or a ConfigMap keeps it in one place.

## Check your understanding

<details>
<summary>1. A service <code>redis</code> is in the namespace <code>cache</code>. Which full name does a pod in <code>argo</code> use?</summary>

`redis.cache.svc.cluster.local`
</details>

<details>
<summary>2. Why did the linter find bugs 1 and 3, but not bug 2?</summary>

Bugs 1 and 3 point to names that should be in the files, and are not. Bug 2 is a valid address. Whether a server answers there can only be seen at runtime.
</details>

<details>
<summary>3. A step is <code>Running</code> for two minutes with no output. What are two possible reasons?</summary>

It may be doing slow, silent work, such as installing packages. Or it may be waiting for something that never answers. Logs, a time limit and knowing the usual duration help you to tell them apart.
</details>

## Exercises

1. Move the MLflow address into a workflow parameter, so that it is written only once.
2. Add `activeDeadlineSeconds: 120` to the template `train`, put the wrong address back, and watch what happens.
3. Add the quality gate from Day 87: register only if `f1_score` is at least 0.80.

## Summary

Large systems often break at the connections between correct parts. Follow each reference and compare the name that is used with the name that exists. A linter finds broken references inside the files, and a real run finds the rest.

**Next:** [Day 92](../day-92-k8s-service-targetport/) looks inside a Service, and finds a wrong port.
