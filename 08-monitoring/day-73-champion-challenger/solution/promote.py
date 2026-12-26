"""Give a new model the production alias only if it beats the current one.

Usage: python promote.py <version>
"""

import sys

from mlflow import MlflowClient

MODEL = "fraud-detector"
ALIAS = "production"

client = MlflowClient()


def f1_of(version: str) -> float:
    run_id = client.get_model_version(MODEL, version).run_id
    return client.get_run(run_id).data.metrics["f1_score"]


def main(challenger: str) -> None:
    champion = client.get_model_version_by_alias(MODEL, ALIAS).version
    old, new = f1_of(champion), f1_of(challenger)
    if new > old:
        client.set_registered_model_alias(MODEL, ALIAS, challenger)
        print(f"promoted v{challenger}: F1 {new} beats {old} (v{champion})")
    else:
        print(f"kept v{champion}: F1 {new} (v{challenger}) does not beat {old}")


if __name__ == "__main__":
    main(sys.argv[1])
