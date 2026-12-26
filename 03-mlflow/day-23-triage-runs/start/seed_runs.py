"""Create ten practice runs to triage. The scores are made up."""

import mlflow

SCORES = {
    "candidate-01": 0.82,
    "candidate-02": 0.71,
    "candidate-03": 0.88,
    "candidate-04": 0.75,
    "candidate-05": 0.64,
    "candidate-06": 0.79,
    "candidate-07": 0.91,
    "candidate-08": 0.85,
    "candidate-09": 0.58,
    "candidate-10": 0.80,
}

mlflow.set_experiment("fraud-detection")
for number, (name, f1) in enumerate(SCORES.items(), start=1):
    with mlflow.start_run(run_name=name):
        mlflow.log_param("max_depth", number)
        mlflow.log_metric("f1_score", f1)
print(f"created {len(SCORES)} runs")
