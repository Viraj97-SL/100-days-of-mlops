"""Four training stages under one MLflow run.

Each stage reads the file written by the stage before it:
raw -> processed -> features -> model -> report
"""

import json
from pathlib import Path

import joblib
import mlflow
import numpy as np
import pandas as pd
import yaml
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import train_test_split


def save(df: pd.DataFrame, path: str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)


def preprocess(config: dict) -> None:
    df = pd.read_csv(config["data"]["raw_path"])
    save(df[df["amount"] >= 50].drop_duplicates(), config["data"]["processed_path"])


def featurize(config: dict) -> None:
    df = pd.read_csv(config["data"]["processed_path"])  # was raw_path
    df["amount_log"] = np.log1p(df["amount"])
    save(df, config["data"]["features_path"])


def train(config: dict) -> None:
    df = pd.read_csv(config["data"]["features_path"])  # was processed_path
    train_df, test_df = train_test_split(
        df, test_size=0.2, random_state=42, stratify=df["is_fraud"]
    )
    save(test_df, config["data"]["test_path"])
    model = RandomForestClassifier(
        n_estimators=config["model"]["n_estimators"],
        max_depth=config["model"]["max_depth"],
        random_state=42,
    ).fit(train_df.drop(columns=["is_fraud"]), train_df["is_fraud"])
    path = Path(config["output"]["model_path"])
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, path)


def evaluate(config: dict) -> None:
    model = joblib.load(config["output"]["model_path"])
    df = pd.read_csv(config["data"]["test_path"])
    X, y = df.drop(columns=["is_fraud"]), df["is_fraud"]
    preds = model.predict(X)
    metrics = {
        "accuracy": accuracy_score(y, preds),
        "f1": f1_score(y, preds),
        "roc_auc": roc_auc_score(y, model.predict_proba(X)[:, 1]),
    }
    path = Path(config["output"]["report_path"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(metrics, indent=2))


def main() -> None:
    config = yaml.safe_load(Path("configs/pipeline_config.yaml").read_text())
    mlflow.set_experiment(config["mlflow"]["experiment_name"])
    with mlflow.start_run(run_name="full-pipeline"):
        model = config["model"]
        mlflow.log_param("model_type", model["type"])
        mlflow.log_param("n_estimators", model["n_estimators"])
        mlflow.log_param("max_depth", model["max_depth"])
        for stage in (preprocess, featurize, train, evaluate):
            print(f"[pipeline] {stage.__name__}")
            stage(config)
        report = Path(config["output"]["report_path"]).read_text()
        mlflow.log_metrics(json.loads(report))
        mlflow.log_artifact(config["output"]["model_path"])


if __name__ == "__main__":
    main()
