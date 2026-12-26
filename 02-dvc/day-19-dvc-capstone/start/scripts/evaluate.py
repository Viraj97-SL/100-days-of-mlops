"""Score the finished model on data it has never seen."""

import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score

FEATURES = ["amount", "hour", "num_tx_past_day"]

test = pd.read_csv("data/processed/test_split.csv")
guess = joblib.load("models/model.pkl").predict(test[FEATURES])
report = {
    "test_rows": len(test),
    "accuracy": round(accuracy_score(test["is_fraud"], guess), 4),
    "f1_score": round(f1_score(test["is_fraud"], guess), 4),
}
Path("reports").mkdir(exist_ok=True)
Path("reports/evaluation.json").write_text(json.dumps(report, indent=2) + "\n")
print(f"Evaluated: {report}")
