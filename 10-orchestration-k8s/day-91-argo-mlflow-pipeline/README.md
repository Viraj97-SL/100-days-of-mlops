# Day 91: Production ML Pipeline with Argo Workflows and MLflow on Kubernetes

**Symptom:** training hangs, and no model reaches the registry.
**Root cause:** three separate wiring mistakes between resources.
**Tools:** Argo Workflows, MLflow, Kubernetes DNS

## The three bugs

| # | Resource | Broken | Fixed |
|---|---|---|---|
| 1 | `fraud-training-pipeline`, `register` step | `{{steps.train.outputs.parameters.runid}}` | `{{steps.train.outputs.parameters.run_id}}` |
| 2 | `fraud-training-pipeline`, `train` and `register` | `http://mlflow.default.svc.cluster.local:5000` | `http://mlflow.mlflow.svc.cluster.local:5000` |
| 3 | `fraud-retraining`, `workflowTemplateRef.name` | `training-pipeline` | `fraud-training-pipeline` |

Bug 2 is about Kubernetes DNS. The format is `<service>.<namespace>.svc.cluster.local`, and MLflow was in the `mlflow` namespace, not `default`.

I made the fixes in the Argo UI. The full files here are the manifests I printed before the fix, with the three changes applied: [`fraud-training-pipeline.yaml`](solution/fraud-training-pipeline.yaml) and [`fraud-retraining.yaml`](solution/fraud-retraining.yaml).

## How I found them

```bash
kubectl get workflowtemplate fraud-training-pipeline -n argo -o yaml
kubectl get cronworkflow fraud-retraining -n argo -o yaml
kubectl get svc -A        # showed which namespace MLflow was in
```

## What went wrong on the way

1. **The first run still hung.** `train` stayed in `Running` because the MLflow address was still wrong.
2. **I read logs from the wrong pod.** Choosing the newest pod in the namespace selected the Argo controller:
   `error: container main is not valid for pod workflow-controller-...`

## Verify

The MLflow UI showed run `silent-swan-389` registered as `fraud-detector` v1. The corrected CronWorkflow also saved successfully.

## Lesson

Each resource looked fine alone; the errors were in the references between them. Compare those references with the live cluster.

`Running` can also be normal: `pip install --quiet` in the container took 60 to 90 seconds without printing anything.

## Production notes

*Added afterwards; not part of the lab.*

- **Lint before applying.** I put each bug back and ran `argo lint --offline`. It caught bugs 1 and 3. It cannot catch bug 2, because a wrong address is still valid YAML; that needs a real run.
- Select only workflow pods when reading logs: `kubectl logs -n argo -l workflows.argoproj.io/workflow=<name> -c main`
- Set `activeDeadlineSeconds` so a wrong address fails instead of hanging.
- Build dependencies into the image. Installing at runtime is slow and not reproducible.
- Keep manifests in Git. A fix made only in the UI is overwritten the next time someone applies the old file.
- The training code logs a fixed `f1_score` of 0.82. It tests the wiring, not a model.
