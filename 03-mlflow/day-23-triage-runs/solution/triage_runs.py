"""Tag the best run as shortlisted and the weak runs as rejected."""

from mlflow import MlflowClient

EXPERIMENT = "fraud-detection"
TAG = "review-status"


def main() -> None:
    client = MlflowClient()
    experiment = client.get_experiment_by_name(EXPERIMENT)
    if experiment is None:
        raise SystemExit(f"Experiment {EXPERIMENT!r} not found.")
    ids = [experiment.experiment_id]

    best = client.search_runs(
        ids,
        "metrics.f1_score > 0.85",
        order_by=["metrics.f1_score DESC"],
        max_results=1,
    )
    weak = client.search_runs(ids, "metrics.f1_score < 0.75")
    for run in best:
        client.set_tag(run.info.run_id, TAG, "shortlisted")
    for run in weak:
        client.set_tag(run.info.run_id, TAG, "rejected")
    print(f"shortlisted {len(best)}, rejected {len(weak)}")


if __name__ == "__main__":
    main()
