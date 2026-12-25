"""Train from a YAML config. Changing a setting needs no code change."""

import sys
from pathlib import Path

import joblib
import mlflow
import pandas as pd
import yaml
from sklearn.ensemble import RandomForestClassifier

MODELS = {"RandomForestClassifier": RandomForestClassifier}


def main(config_path: str) -> None:
    config = yaml.safe_load(Path(config_path).read_text())
    params = dict(config["model"])
    model = MODELS[params.pop("type")](**params)

    df = pd.read_csv(config["data"]["train_path"])
    target = config["data"]["target_column"]
    model.fit(df.drop(columns=[target]), df[target])

    model_path = Path(config["output"]["model_path"])
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, model_path)

    mlflow.set_experiment(config["mlflow"]["experiment_name"])
    with mlflow.start_run():
        mlflow.log_params(params)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "configs/train_config.yaml")
