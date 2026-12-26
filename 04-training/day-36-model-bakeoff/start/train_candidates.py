"""Score three model families on the same folds, one MLflow run each."""

import mlflow
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

CANDIDATES = {
    "random_forest": RandomForestClassifier(max_depth=5, random_state=42),
    "gradient_boosting": GradientBoostingClassifier(max_depth=3, random_state=42),
    "logistic_regression": make_pipeline(StandardScaler(), LogisticRegression()),
}

df = pd.read_csv("data/train.csv")
X, y = df.drop(columns=["is_fraud"]), df["is_fraud"]
cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)

mlflow.set_experiment("bakeoff")
for name, model in CANDIDATES.items():
    scores = cross_val_score(model, X, y, cv=cv, scoring="f1")
    with mlflow.start_run(run_name=name, tags={"candidate": name}):
        mlflow.log_metric("f1_score", scores.mean())
        mlflow.log_metric("f1_std", scores.std())
    print(f"{name:20} f1 = {scores.mean():.3f} (spread {scores.std():.3f})")
