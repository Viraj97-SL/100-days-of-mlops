"""Create the team experiments. Safe to run more than once."""

from mlflow import MlflowClient

EXPERIMENTS = {
    "fraud-detection": {
        "team": "ml-platform",
        "mlflow.note.content": "Detects fraudulent transactions.",
    },
    "churn-prediction": {"team": "analytics"},
}


def main() -> None:
    client = MlflowClient()
    for name, tags in EXPERIMENTS.items():
        existing = client.get_experiment_by_name(name)
        if existing:
            experiment_id = existing.experiment_id
        else:
            experiment_id = client.create_experiment(name)
        for key, value in tags.items():
            client.set_experiment_tag(experiment_id, key, value)
        print(f"{name}: ready")


if __name__ == "__main__":
    main()
