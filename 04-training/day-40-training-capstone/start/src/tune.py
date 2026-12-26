"""Stage 2: try ten combinations and log each one, model included."""

import mlflow
import optuna
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split

FAMILIES = {
    "random_forest": RandomForestClassifier,
    "gradient_boosting": GradientBoostingClassifier,
}

df = pd.read_csv("data/train.csv")
X, y = df.drop(columns=["is_fraud"]), df["is_fraud"]
X_train, X_valid, y_train, y_valid = train_test_split(
    X, y, test_size=0.25, random_state=42, stratify=y
)


def objective(trial) -> float:
    family = trial.suggest_categorical("model_type", list(FAMILIES))
    params = {
        "n_estimators": trial.suggest_int("n_estimators", 20, 150),
        "max_depth": trial.suggest_int("max_depth", 2, 8),
    }
    with mlflow.start_run(tags={"model_type": family}):
        model = FAMILIES[family](**params, random_state=42).fit(X_train, y_train)
        preds = model.predict(X_valid)
        score = f1_score(y_valid, preds)
        mlflow.log_params(params)
        mlflow.log_metric("f1_score", score)
        mlflow.log_metric("accuracy", accuracy_score(y_valid, preds))
        mlflow.sklearn.log_model(
            model, name="model", skops_trusted_types=["sklearn.tree._tree.Tree"]
        )
    return score


mlflow.set_experiment("fraud-detection-tuning")
study = optuna.create_study(
    direction="maximize", sampler=optuna.samplers.TPESampler(seed=42)
)
study.optimize(objective, n_trials=10)
print(f"[tune] best f1 {study.best_value:.3f} with {study.best_params}")
