"""Train a fraud model and write its scores to metrics.json."""

import json
from pathlib import Path

import joblib
import pandas as pd
import yaml
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split

FEATURES = ["amount", "hour", "num_tx_past_day"]

params = yaml.safe_load(Path("params.yaml").read_text())
rows = pd.read_csv("data/processed/train.csv")

# Keep a quarter of the training rows aside to score the model on.
X_fit, X_val, y_fit, y_val = train_test_split(
    rows[FEATURES], rows["is_fraud"], test_size=0.25, random_state=42
)
model = RandomForestClassifier(n_estimators=params["n_estimators"], random_state=42)
model.fit(X_fit, y_fit)
guess = model.predict(X_val)

Path("models").mkdir(exist_ok=True)
joblib.dump(model, "models/model.pkl")
scores = {
    "accuracy": round(accuracy_score(y_val, guess), 4),
    "f1_score": round(f1_score(y_val, guess), 4),
}
Path("metrics.json").write_text(json.dumps(scores, indent=2) + "\n")
print(f"Trained {params['n_estimators']} trees: {scores}")
