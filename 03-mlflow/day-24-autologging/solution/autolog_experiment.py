"""Record a training run with autologging instead of manual log calls."""

import mlflow
import numpy as np
from sklearn.linear_model import LogisticRegression

mlflow.set_experiment("autolog-demo")
mlflow.autolog()  # must come before fit()

X = np.array([[0.0], [1.0], [2.0], [3.0]])
y = np.array([0, 0, 1, 1])
LogisticRegression(C=1.0, max_iter=200).fit(X, y)
