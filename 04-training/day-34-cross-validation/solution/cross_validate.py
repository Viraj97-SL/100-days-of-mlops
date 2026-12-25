"""Cross-validate a model, logging each fold as a nested MLflow run."""

import json
from pathlib import Path

import mlflow
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold

METRICS = ("accuracy", "f1", "roc_auc")


def main() -> None:
    df = pd.read_csv("data/train.csv")
    X, y = df.drop(columns=["is_fraud"]), df["is_fraud"]
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    mlflow.set_experiment("fraud-detection-cv")
    folds = []
    with mlflow.start_run(run_name="cv-parent"):
        mlflow.log_param("n_splits", cv.get_n_splits())
        for index, (train, test) in enumerate(cv.split(X, y), start=1):
            model = RandomForestClassifier(max_depth=5, random_state=42)
            model.fit(X.iloc[train], y.iloc[train])
            preds = model.predict(X.iloc[test])
            proba = model.predict_proba(X.iloc[test])[:, 1]
            fold = {
                "accuracy": accuracy_score(y.iloc[test], preds),
                "f1": f1_score(y.iloc[test], preds),
                "roc_auc": roc_auc_score(y.iloc[test], proba),
            }
            with mlflow.start_run(run_name=f"fold-{index}", nested=True):
                mlflow.log_param("fold", index)
                mlflow.log_metrics(fold)
            folds.append({"fold": index, **fold})

        report = {}
        for name in METRICS:
            values = [fold[name] for fold in folds]
            report[f"mean_{name}"] = float(np.mean(values))
            report[f"std_{name}"] = float(np.std(values))
        mlflow.log_metrics(report)
        report["folds"] = folds

        path = Path("reports/cv_results.json")
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(report, indent=2))
        mlflow.log_artifact(str(path))


if __name__ == "__main__":
    main()
