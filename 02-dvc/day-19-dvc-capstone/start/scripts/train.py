"""Split the clean data, train a model, and save the unseen part for later."""

import json
from pathlib import Path

import joblib
import pandas as pd
import yaml
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import cross_val_score, train_test_split

FEATURES = ["amount", "hour", "num_tx_past_day"]

params = yaml.safe_load(Path("params.yaml").read_text())
rows = pd.read_csv("data/processed/clean.csv")
train, test = train_test_split(
    rows,
    test_size=params["test_size"],
    random_state=params["random_seed"],
    stratify=rows["is_fraud"],
)
test.to_csv("data/processed/test_split.csv", index=False)

model = RandomForestClassifier(
    n_estimators=params["n_estimators"],
    max_depth=params["max_depth"],
    random_state=params["random_seed"],
)
# Score on five different parts of the training data, never on the test data.
scores = cross_val_score(model, train[FEATURES], train["is_fraud"], cv=5, scoring="f1")
model.fit(train[FEATURES], train["is_fraud"])

Path("models").mkdir(exist_ok=True)
joblib.dump(model, "models/model.pkl")
metrics = {"cv_f1_score": round(float(scores.mean()), 4)}
Path("metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
print(f"Trained on {len(train)} rows: {metrics}")
