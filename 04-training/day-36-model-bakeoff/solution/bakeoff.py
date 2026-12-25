"""Write a report naming the candidate with the highest F1 score."""

import json
from pathlib import Path

import mlflow

EXPERIMENT = "bakeoff"


def main() -> None:
    runs = mlflow.search_runs(
        experiment_names=[EXPERIMENT],
        filter_string="attributes.status = 'FINISHED'",
        order_by=["metrics.f1_score DESC"],
        max_results=1,
    )
    if runs.empty:
        raise SystemExit(f"No finished runs in {EXPERIMENT!r}. Run the trainers first.")

    winner = runs.iloc[0]
    report = {
        "model_type": winner["tags.candidate"],
        "run_id": winner["run_id"],
        "f1_score": float(winner["metrics.f1_score"]),
    }
    path = Path("reports/winner.json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report, indent=2))
    print(report)


if __name__ == "__main__":
    main()
