"""Stage 4: register the selected model."""

import json
from pathlib import Path

import mlflow

MODEL = "fraud-detector"


def main() -> None:
    selection = json.loads(Path("reports/selection.json").read_text())
    version = mlflow.register_model(f"runs:/{selection['run_id']}/model", MODEL)
    # TODO: point the "staging" alias at this version.
    print(f"[register] {MODEL} v{version.version}")


if __name__ == "__main__":
    main()
