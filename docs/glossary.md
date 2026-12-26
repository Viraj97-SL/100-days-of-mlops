# Glossary

Short, plain definitions of the terms used in these lessons. The day in brackets is where each one is explained properly.

## Machine learning

| Term | Meaning |
|---|---|
| **Model** | A program that learned a pattern from examples instead of being told the rules |
| **Training** | Showing the model examples so that it learns the pattern |
| **Inference** | Using a trained model to answer a new question ([57](../07-serving/day-57-flask-api/)) |
| **Feature** | One input the model looks at, such as the amount of a payment |
| **Label** | The right answer in the training data, such as "fraud" or "not fraud" |
| **Hyperparameter** | A setting you choose before training, such as the number of trees ([35](../04-training/day-35-optuna-tuning/)) |
| **Accuracy** | The share of all answers that were right. Misleading when one answer is rare ([33](../04-training/day-33-evaluation-report/)) |
| **Precision** | Of the payments we flagged, how many really were fraud |
| **Recall** | Of all real fraud, how much we found |
| **F1 score** | One number that combines precision and recall |
| **Data leakage** | Letting the model see information it would not have in real life ([41](../05-features-secrets-data-quality/day-41-feast-training-set/)) |
| **Data drift** | Real data slowly becoming different from the training data ([69](../08-monitoring/day-69-drift-table/)) |
| **Cross-validation** | Testing a model several times on different parts of the data ([34](../04-training/day-34-cross-validation/)) |

## Tools and working habits

| Term | Meaning |
|---|---|
| **Virtual environment** | A folder with its own Python libraries, separate from other projects ([1](../01-foundations/day-01-virtual-environments/)) |
| **Dependency** | A library that your code needs |
| **Lockfile** | The exact version of every library, so everyone installs the same ones ([3](../01-foundations/day-03-uv-lockfile/)) |
| **Repository** | A project folder whose history is kept by Git |
| **Commit** | One saved step in that history |
| **Branch** | A separate line of work that can be merged back later |
| **Pull request** | A request to merge a branch, where others can review it ([76](../09-ci-cd/day-76-lint-and-test/)) |
| **Artifact** | A file produced by a run, such as a model or a chart |
| **Registry** | A shared store for finished things, such as models or container images |
| **Alias** | A movable label, such as `champion`, that points to one version ([25](../03-mlflow/day-25-model-registry/)) |

## Computers and networks

| Term | Meaning |
|---|---|
| **Server** | A program that waits for requests and answers them ([2](../01-foundations/day-02-jupyterlab-config/)) |
| **Port** | A number that picks out one program on a computer |
| **localhost** | "This computer". Inside a container, it means that container ([67](../08-monitoring/day-67-grafana-data-source/)) |
| **API** | An agreed way for programs to talk to each other |
| **Exit code** | The number a program returns when it ends. 0 means success; anything else means failure |
| **Environment variable** | A named value given to a program from outside its code |
| **Container** | A program packed together with everything it needs to run ([50](../06-docker/day-50-training-image/)) |
| **Image** | The template that containers are started from |
| **Reverse proxy** | A server that receives requests and passes them to the right program ([64](../07-serving/day-64-api-gateway/)) |

## Automation and operations

| Term | Meaning |
|---|---|
| **CI** (continuous integration) | Checking every change automatically ([76](../09-ci-cd/day-76-lint-and-test/)) |
| **CD** (continuous delivery) | Releasing checked changes automatically ([81](../09-ci-cd/day-81-release-workflow/)) |
| **Pipeline** | A series of steps in which each uses the result of the one before |
| **DAG** | A map of which step depends on which, with no loops ([14](../02-dvc/day-14-dvc-pipeline/)) |
| **Orchestrator** | A tool that runs pipelines: in order, on time, and again after a failure ([85](../10-orchestration-k8s/day-85-first-argo-workflow/)) |
| **Gate** | A check that stops the process if something is not good enough ([48](../05-features-secrets-data-quality/day-48-blocking-ci-gate/)) |
| **Metric** | A number measured over time, such as requests per second ([67](../08-monitoring/day-67-grafana-data-source/)) |
| **Canary release** | Giving a new version a little traffic first ([65](../07-serving/day-65-canary-rollout/)) |
| **Kubernetes** | A system that runs containers across many computers ([92](../10-orchestration-k8s/day-92-k8s-service-targetport/)) |
| **Pod** | The smallest thing Kubernetes runs: one or more containers together |
