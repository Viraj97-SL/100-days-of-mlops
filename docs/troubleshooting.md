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

## MLflow

| Symptom | Likely cause | Check first | Day |
|---|---|---|---|
| Server will not start | Database folder missing, or wrong driver | The server log | [20](../03-mlflow/day-20-mlflow-server/), [29](../03-mlflow/day-29-remote-artifact-store/) |
| No **Register Model** button | The model is listed on another tab | The run's Overview tab | [25](../03-mlflow/day-25-model-registry/) |
| Same input, different prediction | Scaling values come from the batch | Where the mean and std are calculated | [27](../03-mlflow/day-27-registry-preprocessing/) |
| `Could not find main among entry points` | No entry point named `main` | `-e <name>` | [28](../03-mlflow/day-28-mlflow-project/) |
| `mlflow run` fails with `No such file or directory: 'None'` | The environment tool is not installed | `--env-manager` | [28](../03-mlflow/day-28-mlflow-project/) |
| `NoCredentialsError` when logging a model | The client uploads directly to storage | Which program makes the call | [29](../03-mlflow/day-29-remote-artifact-store/) |
| `curl` reports status `000` | Nothing is answering yet | Wait, then check the port | [30](../03-mlflow/day-30-serve-and-monitor/) |

## Training

| Symptom | Likely cause | Check first | Day |
|---|---|---|---|
| Scores change on every run | A random step has no seed | Data split and model | [32](../04-training/day-32-reproducible-training/) |
| Tuning saves the worst settings | Search direction is `minimize` | `create_study(direction=...)` | [35](../04-training/day-35-optuna-tuning/) |
| Pipeline succeeds but ignores a stage | A stage reads the wrong file | Row counts between stages | [37](../04-training/day-37-pipeline-wiring/) |
| `Run with UUID ... is already active` | A run was started inside another | Indentation, or `nested=True` | [38](../04-training/day-38-parallel-training/) |
| `forward() missing 1 required positional argument` | The model was called with no input | Extra `()` after `.to(device)` | [39](../04-training/day-39-pytorch-checkpointing/) |
| A report is empty although the code looks right | It is overwritten later in the file | Every write to that file | [40](../04-training/day-40-training-capstone/) |

## Features, secrets and data quality

| Symptom | Likely cause | Check first | Day |
|---|---|---|---|
| Feast loads zero rows with no error | End date too early, or TTL too short | The date range printed by the command | [43](../05-features-secrets-data-quality/day-43-feast-online-store/) |
| `feast apply` fails on an unrelated script | It runs every Python file in the folder | `if __name__ == "__main__":` | [43](../05-features-secrets-data-quality/day-43-feast-online-store/) |
| Vault login works, but reading gives 403 | Misspelt policy, or `/data/` missing from the path | The token's policies | [45](../05-features-secrets-data-quality/day-45-vault-approle/) |
| Real data fails a check that test data passed | The rule or the data is wrong | The failing values | [47](../05-features-secrets-data-quality/day-47-debug-failing-checkpoint/) |
| A CI check never fails | Its error code is ignored | `continue-on-error`, `\|\| true` | [48](../05-features-secrets-data-quality/day-48-blocking-ci-gate/) |

## Docker

| Symptom | Likely cause | Check first | Day |
|---|---|---|---|
| `port is already allocated` | Another container is using it | `docker ps` | [51](../06-docker/day-51-multi-stage-build/) |
| A port answers with the wrong service | Port mappings are swapped | `docker compose ps` | [52](../06-docker/day-52-compose-dev-stack/) |
| App works but is `unhealthy` | Wrong address, or a tool missing from the image | Run the check with `docker exec` | [55](../06-docker/day-55-healthcheck/) |

## Serving

| Symptom | Likely cause | Check first | Day |
|---|---|---|---|
| `externally-managed-environment` from pip | The system's Python is protected | Use a virtual environment | [57](../07-serving/day-57-flask-api/) |
| Predictions are wrong with no error | Columns in the wrong order, or missing fields set to 0 | Input just before `predict` | [57](../07-serving/day-57-flask-api/), [59](../07-serving/day-59-batch-predictions/) |
| The same error after every fix | You are not changing what the error describes | Compare with the original file | [63](../07-serving/day-63-async-redis/) |
| nginx returns 404 for a working app | `location` missing, or the last slash in `proxy_pass` | `nginx.conf` | [64](../07-serving/day-64-api-gateway/) |
| nginx returns HTML instead of JSON | It cannot reach the app | Host and port in `upstream` | [66](../07-serving/day-66-production-stack/) |

## Monitoring

| Symptom | Likely cause | Check first | Day |
|---|---|---|---|
| Grafana cannot reach Prometheus at `localhost` | Inside a container, `localhost` is that container | Use the service name | [67](../08-monitoring/day-67-grafana-data-source/) |
| A failed quality check does not stop CI | The script prints the failure but exits with 0 | `echo $?` after running it | [70](../08-monitoring/day-70-quality-gates/) |
| An alert fires, but nobody is told | Its labels do not match a notification policy | Labels on the alert rule | [72](../08-monitoring/day-72-alert-routing/) |
| Grafana stops at startup after adding alert files | A policy names a contact point that does not exist | `docker logs` for Grafana | [72](../08-monitoring/day-72-alert-routing/) |
| `UntrustedTypesFoundException` when saving a model | MLflow's safe file format does not trust tree models by default | `skops_trusted_types` | [73](../08-monitoring/day-73-champion-challenger/) |
| Every metric is frozen, but `/metrics` works | The thread that updates them has crashed | The program's log | [74](../08-monitoring/day-74-business-metric/) |
| Empty panels and no clear error | One link in the chain is broken | Test each link, starting at the source | [75](../08-monitoring/day-75-broken-monitoring-stack/) |

## CI/CD

| Symptom | Likely cause | Check first | Day |
|---|---|---|---|
| Your fix is right, but the check still fails | You changed a different branch from the pull request | `git branch -a` and the open pull requests | [77](../09-ci-cd/day-77-data-quality-job/) |
| A replace command changed too many lines | The pattern matched more than you expected | `git diff` before you commit | [78](../09-ci-cd/day-78-test-matrix/) |
| `upload-artifact` is rejected | Wrong major version for your platform | v3 for the lab's Gitea, v4 or later for GitHub | [79](../09-ci-cd/day-79-upload-artifacts/) |
| The token is set, but MLflow refuses the login | MLflow reads `MLFLOW_TRACKING_TOKEN` | The variable's name | [80](../09-ci-cd/day-80-repository-secrets/) |
| `commit ... is a merge but no -m option was given` | A merge has two parents | `git revert -m 1` | [83](../09-ci-cd/day-83-revert-a-merge/) |
| Merging a branch again says `Already up to date` | It was merged before and then reverted | Revert the revert | [83](../09-ci-cd/day-83-revert-a-merge/) |
| An administrator can still merge red code | The branch rule does not cover administrators | The admin override setting | [84](../09-ci-cd/day-84-branch-protection/) |

## Orchestration and Kubernetes

| Symptom | Likely cause | Check first | Day |
|---|---|---|---|
| A DAG step fails because a file is missing | It does not wait for the step that writes the file | `dependencies` | [86](../10-orchestration-k8s/day-86-argo-dag-dependencies/) |
| The workflow is green, but no model was registered | A `when` condition skipped the step | The status of each step | [87](../10-orchestration-k8s/day-87-argo-quality-gate/) |
| Prefect flow succeeds but a step is missing from the graph | Function has no `@task` | Decorators on every function the flow calls | [88](../10-orchestration-k8s/day-88-prefect-missing-task/) |
| Argo fan-in step never runs | A parallel branch failed | Status of each fan-out branch | [89](../10-orchestration-k8s/day-89-argo-fan-out/) |
| CronWorkflow creates no child workflows | Missing `schedules` | `kubectl get cronworkflow -n argo -o yaml` | [90](../10-orchestration-k8s/day-90-argo-cronworkflow/) |
| Training step stays in `Running` | Wrong MLflow address, or a silent `pip install` | `kubectl get svc -A`, then wait 90 seconds | [91](../10-orchestration-k8s/day-91-argo-mlflow-pipeline/) |
| `container main is not valid for pod workflow-controller-...` | Logs requested from the controller, not a workflow pod | Select pods by workflow label | [91](../10-orchestration-k8s/day-91-argo-mlflow-pipeline/) |
| Pods are ready but the Service fails | `targetPort` does not match the container | Port in the Service endpoints | [92](../10-orchestration-k8s/day-92-k8s-service-targetport/) |
