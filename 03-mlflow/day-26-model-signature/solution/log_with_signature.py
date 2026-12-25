"""Log a model with an input schema that MLflow enforces."""

import mlflow
import mlflow.sklearn
import pandas as pd
from mlflow.models import infer_signature
from sklearn.linear_model import LogisticRegression

X = pd.DataFrame({"amount": [10.0, 25.5, 900.0, 1200.0], "num_txn": [1, 2, 9, 12]})
y = [0, 0, 1, 1]
model = LogisticRegression(max_iter=1000).fit(X, y)

mlflow.set_experiment("fraud-signature")
with mlflow.start_run():
    signature = infer_signature(X, model.predict(X))
    mlflow.sklearn.log_model(model, name="model", signature=signature, input_example=X)
