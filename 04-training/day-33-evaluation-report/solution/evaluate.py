"""Evaluate a trained model: five metrics and a confusion matrix."""

import json
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")  # no display on a server

import matplotlib.pyplot as plt
import mlflow
import pandas as pd
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

REPORTS = Path("reports")


def main() -> None:
    model = joblib.load("models/model.pkl")
    df = pd.read_csv("data/test.csv")
    X, y = df.drop(columns=["is_fraud"]), df["is_fraud"]
    preds = model.predict(X)
    proba = model.predict_proba(X)[:, 1]

    metrics = {
        "accuracy": accuracy_score(y, preds),
        "precision": precision_score(y, preds),
        "recall": recall_score(y, preds),
        "f1_score": f1_score(y, preds),
        "auc_roc": roc_auc_score(y, proba),  # probabilities, not class labels
    }

    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "metrics.json").write_text(json.dumps(metrics, indent=2))
    ConfusionMatrixDisplay.from_predictions(y, preds, cmap="Blues")
    plt.savefig(REPORTS / "confusion_matrix.png", dpi=100)

    mlflow.set_experiment("fraud-detection-eval")
    with mlflow.start_run(run_name="evaluation"):
        mlflow.log_metrics(metrics)
        mlflow.log_artifact(str(REPORTS / "metrics.json"))
        mlflow.log_artifact(str(REPORTS / "confusion_matrix.png"))


if __name__ == "__main__":
    main()
