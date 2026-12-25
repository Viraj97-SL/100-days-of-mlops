"""Stage 5: combine the results of every stage into one report."""

import json
from pathlib import Path

import mlflow

REPORTS = Path("reports")


def main() -> None:
    validation = json.loads((REPORTS / "validation_status.json").read_text())
    selection = json.loads((REPORTS / "selection.json").read_text())
    trials = mlflow.search_runs(experiment_names=["fraud-detection-tuning"])

    report = {
        # No default: a missing status must fail, not read as "ok".
        "validation_status": validation["status"],
        "best_model": selection["model_type"],
        "best_params": mlflow.get_run(selection["run_id"]).data.params,
        "metrics": {"f1_score": selection["f1_score"]},
        "total_trials": len(trials),
    }
    (REPORTS / "training_report.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
