"""Tune a RandomForest with Optuna, logging every trial to MLflow."""

import os
from pathlib import Path

import mlflow
import optuna
import pandas as pd
import yaml
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_score

N_TRIALS = int(os.getenv("N_TRIALS", "20"))


def objective(trial, X, y) -> float:
    params = {
        "n_estimators": trial.suggest_int("n_estimators", 50, 500),
        "max_depth": trial.suggest_int("max_depth", 3, 20),
    }
    with mlflow.start_run():
        mlflow.log_params(params)
        model = RandomForestClassifier(**params, random_state=42)
        cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)
        score = float(cross_val_score(model, X, y, cv=cv, scoring="f1").mean())
        mlflow.log_metric("f1_score", score)
    return score


def main() -> None:
    df = pd.read_csv("data/train.csv")
    X, y = df.drop(columns=["is_fraud"]), df["is_fraud"]
    mlflow.set_experiment("hyperopt-tuning")

    # F1 is better when higher. Optuna minimises unless told otherwise.
    study = optuna.create_study(
        direction="maximize", sampler=optuna.samplers.TPESampler(seed=42)
    )
    study.optimize(lambda trial: objective(trial, X, y), n_trials=N_TRIALS)

    path = Path("configs/best_params.yaml")
    path.parent.mkdir(exist_ok=True)
    path.write_text(yaml.safe_dump(study.best_params))


if __name__ == "__main__":
    main()
