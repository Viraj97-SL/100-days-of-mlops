"""Train two fraud models on scaled data and log each one as a run.

Needs data/train.csv and data/test.csv from practice/make_data.py.
"""

import mlflow
import mlflow.sklearn
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score

FEATURES = ["amount", "hour", "num_tx_past_day"]
CANDIDATES = {
    "baseline": {"class_weight": None},
    "improved": {"class_weight": "balanced"},
}

train, test = pd.read_csv("data/train.csv"), pd.read_csv("data/test.csv")

# Both sets are scaled with the average and spread of the TRAINING data.
mean, std = train[FEATURES].mean(), train[FEATURES].std()
X_train = ((train[FEATURES] - mean) / std).to_numpy()
X_test = ((test[FEATURES] - mean) / std).to_numpy()

mlflow.set_experiment("fraud-detection")
for name, params in CANDIDATES.items():
    model = LogisticRegression(**params)
    model.fit(X_train, train["is_fraud"])
    f1 = f1_score(test["is_fraud"], model.predict(X_test))
    with mlflow.start_run(run_name=name):
        mlflow.log_params(params)
        mlflow.log_metric("f1_score", f1)
        mlflow.sklearn.log_model(model, name="model")
    print(f"{name}: f1_score={f1:.2f}")
