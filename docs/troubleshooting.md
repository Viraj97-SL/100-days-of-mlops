# Troubleshooting index

Start from what you can see.

## Python and project setup

| Symptom | Likely cause | Check first | Day |
|---|---|---|---|
| Jupyter runs but cannot be reached | Listening on `127.0.0.1`, or moved to another port | Address and port in the startup log | [2](../01-foundations/day-02-jupyterlab-config/) |
| `missing separator` from Make | Spaces instead of a tab | `cat -A Makefile` | [5](../01-foundations/day-05-makefile/) |
| `make all` skips a step | Step missing from the dependency list | `make -n all` | [5](../01-foundations/day-05-makefile/) |
| pre-commit keeps failing on Ruff | The hook reports but does not fix | `args: [--fix]` on the hook | [8](../01-foundations/day-08-pre-commit/) |
| `expected token 'end of statement block', got '='` | `=` used instead of `==` in Jinja2 | The last lines of the traceback | [9](../01-foundations/day-09-cookiecutter/) |

## DVC

| Symptom | Likely cause | Check first | Day |
|---|---|---|---|
| `dvc push` or `dvc pull` fails | Wrong address, bucket or credentials | `.dvc/config` and `.dvc/config.local` | [12](../02-dvc/day-12-dvc-remote-push/), [13](../02-dvc/day-13-dvc-pull/) |
| `failed to reproduce ... No such file or directory` | An input name does not match the earlier output | `dvc dag` | [14](../02-dvc/day-14-dvc-pipeline/) |
| `Parameters '...' are missing from 'params.yaml'` | Wrong key, or the file is in the wrong folder | `params.yaml` sits next to `dvc.yaml` | [15](../02-dvc/day-15-dvc-params/), [16](../02-dvc/day-16-dvc-metrics/) |
| ``syntax error near unexpected token `newline'`` | A `<placeholder>` was left in the command | The command itself | [17](../02-dvc/day-17-dvc-experiments/) |
| Two versions have the same dataset hash | The new data was not added or committed | `git diff` on the `.dvc` file | [18](../02-dvc/day-18-data-branches/) |
| `output '...' does not exist` | The script writes a different filename | What the script actually saves | [19](../02-dvc/day-19-dvc-capstone/) |

## Orchestration and Kubernetes

| Symptom | Likely cause | Check first | Day |
|---|---|---|---|
| Prefect flow succeeds but a step is missing from the graph | Function has no `@task` | Decorators on every function the flow calls | [88](../10-orchestration-k8s/day-88-prefect-missing-task/) |
| Argo fan-in step never runs | A parallel branch failed | Status of each fan-out branch | [89](../10-orchestration-k8s/day-89-argo-fan-out/) |
| CronWorkflow creates no child workflows | Missing `schedules` | `kubectl get cronworkflow -n argo -o yaml` | [90](../10-orchestration-k8s/day-90-argo-cronworkflow/) |
| Training step stays in `Running` | Wrong MLflow address, or a silent `pip install` | `kubectl get svc -A`, then wait 90 seconds | [91](../10-orchestration-k8s/day-91-argo-mlflow-pipeline/) |
| `container main is not valid for pod workflow-controller-...` | Logs requested from the controller, not a workflow pod | Select pods by workflow label | [91](../10-orchestration-k8s/day-91-argo-mlflow-pipeline/) |
| Pods are ready but the Service fails | `targetPort` does not match the container | Port in the Service endpoints | [92](../10-orchestration-k8s/day-92-k8s-service-targetport/) |
