"""Register the baseline as v1 (challenger) and the improved run as v2 (champion)."""

import mlflow
from mlflow import MlflowClient

EXPERIMENT = "fraud-detection"
MODEL = "fraud-detector"
ALIASES = {"baseline": "challenger", "improved": "champion"}


def main() -> None:
    client = MlflowClient()
    experiment = client.get_experiment_by_name(EXPERIMENT)
    if experiment is None:
        raise SystemExit(f"Experiment {EXPERIMENT!r} not found.")

    for run_name, alias in ALIASES.items():
        runs = client.search_runs(
            [experiment.experiment_id], f"attributes.run_name = '{run_name}'"
        )
        if len(runs) != 1:
            raise SystemExit(f"Expected one {run_name!r} run, found {len(runs)}.")
        version = mlflow.register_model(f"runs:/{runs[0].info.run_id}/model", MODEL)
        client.set_registered_model_alias(MODEL, alias, version.version)
        print(f"{MODEL} v{version.version}: {alias}")
    client.update_registered_model(MODEL, description="Fraud detection model.")


if __name__ == "__main__":
    main()
