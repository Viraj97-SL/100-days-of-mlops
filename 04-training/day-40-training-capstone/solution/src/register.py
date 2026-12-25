"""Stage 4: register the selected model under the staging alias."""

import json
from pathlib import Path

import mlflow
from mlflow import MlflowClient

MODEL = "fraud-detector"
RELEASE_ALIAS = "staging"


def main() -> None:
    selection = json.loads(Path("reports/selection.json").read_text())
    version = mlflow.register_model(f"runs:/{selection['run_id']}/model", MODEL)
    MlflowClient().set_registered_model_alias(MODEL, RELEASE_ALIAS, version.version)
    print(f"[register] {MODEL} v{version.version}: {RELEASE_ALIAS}")


if __name__ == "__main__":
    main()
