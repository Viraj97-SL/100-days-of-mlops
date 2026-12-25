"""Log one run: parameters, metrics and a model."""

import mlflow
import mlflow.sklearn
import numpy as np
from sklearn.dummy import DummyClassifier

params = {"n_estimators": 100, "max_depth": 5, "random_state": 42}
model = DummyClassifier(strategy="most_frequent").fit(np.array([[0.0], [1.0]]), [0, 1])

# Fixed example scores. They are not measured from real data.
accuracy = 0.92
f1 = 0.89

with mlflow.start_run():
    mlflow.log_params(params)
    mlflow.log_metric("accuracy", accuracy)
    mlflow.log_metric("f1_score", f1)
    mlflow.sklearn.log_model(model, name="model")
