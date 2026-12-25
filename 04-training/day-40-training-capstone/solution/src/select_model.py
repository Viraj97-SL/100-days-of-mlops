"""Stage 3: pick the best run and check it against the release threshold."""

import json
from pathlib import Path

import mlflow

RELEASE_THRESHOLD = 0.4


def main() -> None:
    runs = mlflow.search_runs(
        experiment_names=["fraud-detection-tuning"],
        order_by=["metrics.f1_score DESC"],
        max_results=1,
    )
    if runs.empty:
        raise SystemExit("[select] no runs found. Run the tune stage first.")

    best = runs.iloc[0]
    score = float(best["metrics.f1_score"])  # was metrics.accuracy
    if not score >= RELEASE_THRESHOLD:  # also rejects NaN
        raise SystemExit(f"[select] best F1 {score:.4f} is below {RELEASE_THRESHOLD}")

    selection = {
        "run_id": best["run_id"],
        "model_type": best["tags.model_type"],
        "f1_score": score,
    }
    Path("reports/selection.json").write_text(json.dumps(selection, indent=2))


if __name__ == "__main__":
    main()
