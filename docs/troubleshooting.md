# Troubleshooting index

Start from what you can see.

| Symptom | Likely cause | Check first | Day |
|---|---|---|---|
| Prefect flow succeeds but a step is missing from the graph | Function has no `@task` | Decorators on every function the flow calls | [88](../10-orchestration-k8s/day-88-prefect-missing-task/) |
| Argo fan-in step never runs | A parallel branch failed | Status of each fan-out branch | [89](../10-orchestration-k8s/day-89-argo-fan-out/) |
| CronWorkflow creates no child workflows | Missing `schedules` | `kubectl get cronworkflow -n argo -o yaml` | [90](../10-orchestration-k8s/day-90-argo-cronworkflow/) |
| Training step stays in `Running` | Wrong MLflow address, or a silent `pip install` | `kubectl get svc -A`, then wait 90 seconds | [91](../10-orchestration-k8s/day-91-argo-mlflow-pipeline/) |
| `container main is not valid for pod workflow-controller-...` | Logs requested from the controller, not a workflow pod | Select pods by workflow label | [91](../10-orchestration-k8s/day-91-argo-mlflow-pipeline/) |
| Pods are ready but the Service fails | `targetPort` does not match the container | Port in the Service endpoints | [92](../10-orchestration-k8s/day-92-k8s-service-targetport/) |
