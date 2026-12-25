"""Time the same training on one worker and on every CPU."""

import time

import mlflow
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

N_JOBS_VALUES = [1, -1]


def main() -> None:
    df = pd.read_csv("data/train.csv")
    X, y = df.drop(columns=["is_fraud"]), df["is_fraud"]
    mlflow.set_experiment("parallel-training")

    times = {}
    for n_jobs in N_JOBS_VALUES:
        name = "serial" if n_jobs == 1 else "parallel"
        with mlflow.start_run(run_name=name):
            mlflow.log_param("n_jobs", n_jobs)
            model = RandomForestClassifier(
                n_estimators=200, random_state=42, n_jobs=n_jobs
            )
            start = time.perf_counter()
            model.fit(X, y)
            times[n_jobs] = time.perf_counter() - start
            mlflow.log_metric("training_time_seconds", times[n_jobs])

    # After the loop: both times are needed.
    with mlflow.start_run(run_name="speedup-summary"):
        mlflow.log_metric("speedup", times[1] / times[-1])


if __name__ == "__main__":
    main()
