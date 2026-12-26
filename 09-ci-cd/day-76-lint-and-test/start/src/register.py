"""Train the model and register it in MLflow."""

import os
import sys

import mlflow

from src.train import evaluate, load, train

REQUIRED = ("MLFLOW_TRACKING_URI", "MLFLOW_TOKEN")


def main():
    missing = [name for name in REQUIRED if not os.environ.get(name)]
    if missing:
        sys.exit(f"Missing environment variables: {', '.join(missing)}")

    model = train(*load("data/train.csv"))
    with mlflow.start_run():
        mlflow.log_metrics(evaluate(model, *load("data/test.csv")))
        mlflow.sklearn.log_model(
            model,
            name="model",
            registered_model_name="fraud-detector",
            serialization_format="cloudpickle",
        )


if __name__ == "__main__":
    main()
