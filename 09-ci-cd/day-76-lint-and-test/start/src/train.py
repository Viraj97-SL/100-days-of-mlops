"""Train the fraud model, then write it and its scores to artifacts/."""

import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, recall_score

ARTIFACTS = Path("artifacts")


def load(path):
    """Return the three input columns and the is_fraud column."""
    table = np.loadtxt(path, delimiter=",", skiprows=1)
    return table[:, :3], table[:, 3].astype(int)


def train(X, y):
    model = RandomForestClassifier(n_estimators=50, max_depth=5, random_state=42)
    return model.fit(X, y)


def evaluate(model, X, y):
    predicted = model.predict(X)
    return {
        "accuracy": round(float(accuracy_score(y, predicted)), 3),
        "recall": round(float(recall_score(y, predicted)), 3),
    }


def main():
    model = train(*load("data/train.csv"))
    metrics = evaluate(model, *load("data/test.csv"))
    ARTIFACTS.mkdir(exist_ok=True)
    joblib.dump(model, ARTIFACTS / "model.joblib")
    (ARTIFACTS / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    print(metrics)


if __name__ == "__main__":
    main()
