"""Train three pipelines that accept raw data, and log each one as a run.

Needs data/train.csv and data/test.csv from practice/make_data.py.
"""

import mlflow
import mlflow.sklearn
import pandas as pd
from mlflow.models import infer_signature
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ["amount", "hour", "num_tx_past_day"]
CANDIDATES = {
    "baseline": {"class_weight": None},
    "improved": {"class_weight": "balanced"},
    "regression": {"class_weight": {0: 10, 1: 1}},
}

train, test = pd.read_csv("data/train.csv"), pd.read_csv("data/test.csv")
X_train = train[FEATURES].astype("float64")
X_test = test[FEATURES].astype("float64")

mlflow.set_experiment("fraud-detection-v2")
for name, params in CANDIDATES.items():
    model = make_pipeline(StandardScaler(), LogisticRegression(**params))
    model.fit(X_train, train["is_fraud"])
    predictions = model.predict(X_test)
    f1 = f1_score(test["is_fraud"], predictions)
    with mlflow.start_run(run_name=name):
        mlflow.log_params(params)
        mlflow.log_metric("f1_score", f1)
        mlflow.sklearn.log_model(
            model,
            name="model",
            signature=infer_signature(X_test, predictions),
        )
    print(f"{name}: f1_score={f1:.2f}")
