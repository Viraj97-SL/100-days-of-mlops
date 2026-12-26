# 100 Days of MLOps

My solutions and notes from the [KodeKloud](https://engineer.kodekloud.com/) 100 Days of MLOps challenge. Each write-up covers what broke, why, how I fixed it, and what I would do differently in production.

**Challenge progress:** 92/100 tasks completed · **Write-ups:** 69/100

## Where to start

- **Have an error?** Use the [troubleshooting index](docs/troubleshooting.md).
- **Good first read:** [Day 91](10-orchestration-k8s/day-91-argo-mlflow-pipeline/), one stuck pipeline with three separate causes.
- **Interested in silent bugs?** Read Days [27](03-mlflow/day-27-registry-preprocessing/), [37](04-training/day-37-pipeline-wiring/), [43](05-features-secrets-data-quality/day-43-feast-online-store/) and [65](07-serving/day-65-canary-rollout/), where nothing crashes but the result is wrong.
- **New to data versioning?** Read [Days 10-19](02-dvc/) in order.
- **Following the challenge?** Try each task before reading the solution.

## How to read a write-up

- **Problem**, **Fix** and **What went wrong** come from my notes and terminal output during the labs.
- **Production notes** were added later and go beyond the lab.
- Anything missing from my notes is marked as missing.

## Run the checks

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

Tests are skipped if their tool is not installed. Feast, Great Expectations and BentoML each need their own environment, from the files in [`tests/requirements/`](tests/requirements/). The Docker tests run only with `DOCKER_TESTS=1`.

CI runs all of these. It also validates the Kubernetes and Argo files and scans for secrets.

## Tasks

### Foundations

| Day | Task | Completed |
|---|---|---|
| 1 | Create a Python Virtual Environment for ML | 2026-05-12 |
| 2 | [Fix a Broken JupyterLab Server Configuration](01-foundations/day-02-jupyterlab-config/) | 2026-05-13 |
| 3 | [Fix a Broken uv Lockfile Specification](01-foundations/day-03-uv-lockfile/) | 2026-05-15 |
| 4 | [Add a .gitignore and Untrack Committed Artifacts](01-foundations/day-04-project-structure/) | 2026-05-16 |
| 5 | [Fix a Broken ML Workflow Makefile](01-foundations/day-05-makefile/) | 2026-05-17 |
| 6 | [Fix a Broken Ruff and Black Configuration](01-foundations/day-06-ruff-black/) | 2026-05-18 |
| 7 | [Test and Package the Fraud-Detection Module](01-foundations/day-07-python-package/) | 2026-05-19 |
| 8 | [Fix a Broken pre-commit Configuration](01-foundations/day-08-pre-commit/) | 2026-05-20 |
| 9 | [Fix a Broken Cookiecutter Template for ML Projects](01-foundations/day-09-cookiecutter/) | 2026-05-21 |

### Data versioning with DVC

| Day | Task | Completed |
|---|---|---|
| 10 | [Initialize DVC in an Existing Git Repository](02-dvc/day-10-dvc-init/) | 2026-05-23 |
| 11 | [Track a Dataset with DVC](02-dvc/day-11-track-dataset/) | 2026-05-24 |
| 12 | [Fix a Broken DVC Remote and Push to SeaweedFS](02-dvc/day-12-dvc-remote-push/) | 2026-05-25 |
| 13 | [Pull DVC-Tracked Data from Remote](02-dvc/day-13-dvc-pull/) | 2026-05-26 |
| 14 | [Create a DVC Pipeline for Data Processing](02-dvc/day-14-dvc-pipeline/) | 2026-05-27 |
| 15 | [Parameterize a DVC Pipeline](02-dvc/day-15-dvc-params/) | 2026-05-28 |
| 16 | [Track ML Metrics with DVC](02-dvc/day-16-dvc-metrics/) | 2026-05-29 |
| 17 | [Run and Compare DVC Experiments](02-dvc/day-17-dvc-experiments/) | 2026-05-31 |
| 18 | [Version Datasets and Models Across Git Branches](02-dvc/day-18-data-branches/) | 2026-06-01 |
| 19 | [Complete a Production DVC Pipeline with SeaweedFS Remote](02-dvc/day-19-dvc-capstone/) | 2026-06-02 |

### Experiment tracking with MLflow

| Day | Task | Completed |
|---|---|---|
| 20 | [Start the MLflow Tracking Server](03-mlflow/day-20-mlflow-server/) | 2026-06-05 |
| 21 | [Log an ML Experiment to MLflow](03-mlflow/day-21-log-experiment/) | 2026-06-07 |
| 22 | [Create and Organize MLflow Experiments](03-mlflow/day-22-organize-experiments/) | 2026-06-08 |
| 23 | [Search, Compare, and Triage MLflow Runs](03-mlflow/day-23-triage-runs/) | 2026-06-09 |
| 24 | [Enable MLflow Autologging](03-mlflow/day-24-autologging/) | 2026-06-14 |
| 25 | [Register, Version, and Manage Model Lifecycle](03-mlflow/day-25-model-registry/) | 2026-06-16 |
| 26 | [Log a Model with a Signature and Validate Inputs](03-mlflow/day-26-model-signature/) | 2026-07-07 |
| 27 | [Load Model from Registry with Custom Preprocessing](03-mlflow/day-27-registry-preprocessing/) | 2026-07-29 |
| 28 | [Fix a Broken MLflow Project and Re-Run It](03-mlflow/day-28-mlflow-project/) | 2026-08-06 |
| 29 | [Fix MLflow's Remote Artifact-Store Wiring (PostgreSQL + SeaweedFS)](03-mlflow/day-29-remote-artifact-store/) | 2026-08-11 |
| 30 | [End-to-End MLflow: Register, Serve, and Monitor the Champion](03-mlflow/day-30-serve-and-monitor/) | 2026-08-12 |

### Training pipelines

| Day | Task | Completed |
|---|---|---|
| 31 | [Fix a Broken Config-Driven Training Setup](04-training/day-31-config-driven/) | 2026-08-15 |
| 32 | [Make a Training Script Reproducible (Seed Discipline)](04-training/day-32-reproducible-training/) | 2026-08-16 |
| 33 | [Fix a Broken Evaluation Script and Metrics Report](04-training/day-33-evaluation-report/) | 2026-08-17 |
| 34 | [Fix a Broken Cross-Validation Loop (Stratified + Aggregates)](04-training/day-34-cross-validation/) | 2026-08-18 |
| 35 | [Fix a Broken Optuna Tuner with MLflow Logging](04-training/day-35-optuna-tuning/) | 2026-08-19 |
| 36 | [Fix a Multi-Model Bake-Off in the MLflow Compare View](04-training/day-36-model-bakeoff/) | 2026-08-23 |
| 37 | [Fix a Four-Stage Training Pipeline's Inter-Stage Wiring](04-training/day-37-pipeline-wiring/) | 2026-08-27 |
| 38 | [Fix a Parallel-Training Bake-Off (n_jobs Backend)](04-training/day-38-parallel-training/) | 2026-08-31 |
| 39 | [Make a PyTorch Trainer Device-Aware with Checkpointing](04-training/day-39-pytorch-checkpointing/) | 2026-09-01 |
| 40 | [Fix and Complete a Five-Stage Training Capstone](04-training/day-40-training-capstone/) | 2026-09-02 |

### Features, secrets and data quality

| Day | Task | Completed |
|---|---|---|
| 41 | [Scaffold a Feast Feature Repository and Build a Training Set](05-features-secrets-data-quality/day-41-feast-training-set/) | 2026-09-03 |
| 42 | [Define a Feast Feature View (Entity + Field Schema)](05-features-secrets-data-quality/day-42-feast-feature-view/) | 2026-09-04 |
| 43 | [Materialize Features and Read Them from the Online Store](05-features-secrets-data-quality/day-43-feast-online-store/) | 2026-09-20 |
| 44 | Store MLflow's Admin Password in HashiCorp Vault | 2026-09-29 |
| 45 | [Authenticate MLflow to Vault via AppRole and Fix Its KV Policy](05-features-secrets-data-quality/day-45-vault-approle/) | 2026-10-01 |
| 46 | [Author Data-Quality Expectations with Great Expectations](05-features-secrets-data-quality/day-46-data-quality-expectations/) | 2026-10-04 |
| 47 | [Debug a Failing Great Expectations Checkpoint](05-features-secrets-data-quality/day-47-debug-failing-checkpoint/) | 2026-10-06 |
| 48 | [Enforce a Data-Quality Checkpoint as a Blocking CI Gate](05-features-secrets-data-quality/day-48-blocking-ci-gate/) | 2026-10-07 |
| 49 | [Secrets + Data-Quality Integration Capstone](05-features-secrets-data-quality/day-49-secrets-quality-capstone/) | 2026-10-09 |

### Docker

| Day | Task | Completed |
|---|---|---|
| 50 | [Create Docker Image for ML Training Environment](06-docker/day-50-training-image/) | 2026-10-10 |
| 51 | [Create Multi-Stage Docker Build for ML Serving](06-docker/day-51-multi-stage-build/) | 2026-10-12 |
| 52 | [Fix a Broken Jupyter + MLflow + SeaweedFS Compose Stack](06-docker/day-52-compose-dev-stack/) | 2026-10-13 |
| 53 | [Fix a Broken PyTorch Dockerfile (CPU-Wheel URL)](06-docker/day-53-pytorch-cpu-image/) | 2026-10-14 |
| 54 | [Push ML Model Images to Container Registry](06-docker/day-54-push-to-registry/) | 2026-10-16 |
| 55 | [Fix a Broken Dockerfile HEALTHCHECK and EXPOSE](06-docker/day-55-healthcheck/) | 2026-10-17 |
| 56 | [Fix a Docker CI Pipeline with Git-SHA Tagging](06-docker/day-56-git-sha-tagging/) | 2026-10-18 |

### Model serving

| Day | Task | Completed |
|---|---|---|
| 57 | [Serve an ML Model with Flask](07-serving/day-57-flask-api/) | 2026-10-20 |
| 58 | [Serve an ML Model with FastAPI](07-serving/day-58-fastapi/) | 2026-10-31 |
| 59 | [Run Batch Predictions on a Dataset](07-serving/day-59-batch-predictions/) | 2026-11-01 |
| 60 | [Package a Model as a BentoML Service](07-serving/day-60-bentoml/) | 2026-11-02 |
| 61 | [Deploy a Model-Serving Container via Portainer](07-serving/day-61-portainer/) | 2026-11-07 |
| 62 | [Implement A/B Testing for Model Deployment](07-serving/day-62-ab-testing/) | 2026-11-09 |
| 63 | [Async Predictions with a Redis-Backed Worker](07-serving/day-63-async-redis/) | 2026-11-13 |
| 64 | [Serve Multiple Models Behind Unified API Gateway](07-serving/day-64-api-gateway/) | 2026-11-14 |
| 65 | [Simulate a Canary Rollout for Model Updates](07-serving/day-65-canary-rollout/) | 2026-11-15 |
| 66 | [Production Model Serving with Docker Compose](07-serving/day-66-production-stack/) | 2026-11-22 |

### Monitoring

| Day | Task | Completed |
|---|---|---|
| 67 | Add Prometheus as a Grafana Data Source | 2026-11-26 |
| 68 | Build a Grafana Time-Series Panel for Prediction Accuracy | 2026-11-27 |
| 69 | Build a Grafana Table Panel for Per-Feature Data Drift | 2026-11-28 |
| 70 | Enforce Accuracy Gates with an Evidently Test Suite and a Grafana Alert | 2026-11-29 |
| 71 | Build a 4-Panel Model-Overview Grafana Dashboard | 2026-11-30 |
| 72 | Configure a Grafana Contact Point and Notification Policy | 2026-12-01 |
| 73 | Promote a Retrained Model via a Champion/Challenger Gate | 2026-12-02 |
| 74 | Add a Custom Business Metric and a Grafana Version Variable | 2026-12-03 |
| 75 | Fix and Complete an End-to-End Monitoring Stack: Prometheus, Grafana, Evidently | 2026-12-04 |

### CI/CD

| Day | Task | Completed |
|---|---|---|
| 76 | Create CI Pipeline for ML Code Linting and Testing | 2026-12-06 |
| 77 | Fix a Failing Data-Quality Job in Gitea Actions | 2026-12-07 |
| 78 | Parallelise Tests via a Gitea Actions Matrix Strategy | 2026-12-08 |
| 79 | Publish CI Training Artefacts via upload-artifact | 2026-12-09 |
| 80 | Wire Repository Secrets into a Gitea Actions Workflow | 2026-12-10 |
| 81 | Tag a Release and Publish to the Gitea Package Registry | 2026-12-12 |
| 82 | Compose Gitea Workflows via workflow_call | 2026-12-13 |
| 83 | Revert a Broken ML Release via the Gitea Revert Button | 2026-12-14 |
| 84 | Enforce Branch Protection on the main Branch | 2026-12-15 |

### Orchestration and Kubernetes

| Day | Task | Completed |
|---|---|---|
| 85 | Submit Your First Argo Workflow | 2026-12-16 |
| 86 | Fix a Broken Argo DAG Dependency Chain | 2026-12-17 |
| 87 | Pass Data Between Argo Steps with Output Parameters and Branching | 2026-12-19 |
| 88 | [Fix a Missing `@task` Decorator in a Prefect Flow](10-orchestration-k8s/day-88-prefect-missing-task/) | 2026-12-20 |
| 89 | [Parallel Model Training with Argo withParam Fan-Out](10-orchestration-k8s/day-89-argo-fan-out/) | 2026-12-21 |
| 90 | [Automated Retraining with Argo CronWorkflow](10-orchestration-k8s/day-90-argo-cronworkflow/) | 2026-12-22 |
| 91 | [Production ML Pipeline: Argo Workflows + MLflow on Kubernetes](10-orchestration-k8s/day-91-argo-mlflow-pipeline/) | 2026-12-24 |
| 92 | [Fix a Service targetPort Mismatch on a Kubernetes Deployment](10-orchestration-k8s/day-92-k8s-service-targetport/) | 2026-12-25 |
| 93 | Fix a Broken HorizontalPodAutoscaler scaleTargetRef | Not yet |
| 94 | Fix a Broken KServe InferenceService storageUri | Not yet |
| 95 | Complete a Kubeflow Pipeline and Run It via the KFP UI | Not yet |
| 96 | Deploy a GitOps Application via the ArgoCD NEW APP Form | Not yet |

### Capstone

| Day | Task | Completed |
|---|---|---|
| 97 | Capstone (1/4): End-to-End MLOps System: Train, Register, Serve | Not yet |
| 98 | Capstone (2/4): Monitoring and Automated Retraining | Not yet |
| 99 | Capstone (3/4): GitOps Continuous Deployment with ArgoCD | Not yet |
| 100 | Capstone (4/4): Close the Loop with Prometheus + Grafana Observability | Not yet |

Linked tasks have a write-up. KodeKloud has revised some tasks since I completed them; those pages say so.

## Note

This is an unofficial personal project, not affiliated with KodeKloud. Tasks are described in my own words. All data and services are from disposable lab environments.
