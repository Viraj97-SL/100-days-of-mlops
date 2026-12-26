"""Run the Feast solutions against a temporary feature repository."""

import json
import shutil

import pytest
from conftest import ROOT, Project

pd = pytest.importorskip("pandas")
pytest.importorskip("feast")

LABS = ROOT / "05-features-secrets-data-quality"
CONFIG = """
project: fraud_detection
provider: local
registry: data/registry.db
online_store: {type: sqlite, path: data/online_store.db}
offline_store: {type: file}
entity_key_serialization_version: 3
"""


def write_transactions(repo, days, amount=10.0):
    """One row per customer 1-3 on each given day of 2024."""
    rows = [
        {
            "customer_id": customer,
            "amount": amount + customer,
            "hour": 9,
            "num_tx_past_day": 1,
            "is_fraud": 0,
            "event_timestamp": pd.Timestamp(day, tz="UTC"),
        }
        for day in days
        for customer in (1, 2, 3)
    ]
    df = pd.DataFrame(rows).astype({"amount": "float32"})
    df.to_parquet(repo.path / "data/transactions.parquet")


@pytest.fixture
def repo(tmp_path, monkeypatch):
    project = Project(tmp_path)
    project.write("feature_store.yaml", CONFIG)
    (tmp_path / "data").mkdir()
    features = LABS / "day-42-feast-feature-view/solution/features.py"
    # Day 43 used a ten-year TTL, which its 2024 data needs.
    project.write("features.py", features.read_text().replace("=365)", "=3650)"))
    for name in ("materialize.sh", "fetch_features.py"):
        shutil.copy(LABS / "day-43-feast-online-store/solution" / name, tmp_path)
    write_transactions(project, ["2024-01-10"])
    monkeypatch.chdir(tmp_path)
    return project


def online_amounts(repo):
    repo.run("python", "fetch_features.py")
    return json.loads((repo.path / "online_features.json").read_text())["amount"]


def test_day_41_builds_a_training_set(tmp_path):
    project = Project(tmp_path)
    project.run("feast", "init", "demo")
    repo = tmp_path / "demo/feature_repo"
    Project(repo).run("feast", "apply")
    script = LABS / "day-41-feast-training-set/solution/build_training_set.py"
    project.run("python", str(script), str(repo), "training.parquet")
    training = pd.read_parquet(tmp_path / "training.parquet")
    assert {"conv_rate", "acc_rate", "avg_daily_trips"} <= set(training.columns)
    assert training["conv_rate"].notna().all()


def test_day_41_join_never_uses_future_values(repo):
    from feast import FeatureStore

    january = pd.read_parquet("data/transactions.parquet")
    write_transactions(repo, ["2024-03-10"], amount=900.0)
    march = pd.read_parquet("data/transactions.parquet")
    pd.concat([january, march]).to_parquet("data/transactions.parquet")
    repo.run("feast", "apply")

    events = pd.DataFrame(
        {
            "customer_id": [1, 1],
            "event_timestamp": pd.to_datetime(["2024-02-01", "2024-04-01"], utc=True),
        }
    )
    joined = FeatureStore(repo_path=".").get_historical_features(
        entity_df=events, features=["customer_transaction_features:amount"]
    )
    by_date = joined.to_df().sort_values("event_timestamp")
    assert by_date["amount"].tolist() == [11.0, 901.0]


def test_day_42_apply_accepts_a_join_key_that_does_not_exist(repo):
    repo.run("feast", "apply")
    source = (repo.path / "features.py").read_text()
    repo.write("features.py", source.replace('["customer_id"]', '["id"]'))
    repo.run("feast", "apply")  # no error, which is the trap
    failed = repo.run("bash", "materialize.sh", "2024-02-01T00:00:00", ok=False)
    assert "id" in failed


def test_day_43_end_date_decides_what_is_loaded(repo):
    repo.run("feast", "apply")
    repo.run("bash", "materialize.sh", "2023-12-31T00:00:00")
    assert online_amounts(repo) == [None] * 5

    repo.run("bash", "materialize.sh", "2024-02-01T00:00:00")
    # Customers 4 and 5 do not exist. Feast returns None, not an error.
    assert online_amounts(repo) == [11.0, 12.0, 13.0, None, None]


def test_day_43_a_future_end_date_skips_later_data(repo):
    repo.run("feast", "apply")
    repo.run("bash", "materialize.sh", "2025-01-01T00:00:00")
    write_transactions(repo, ["2024-01-10", "2024-06-01"], amount=500.0)
    repo.run("bash", "materialize.sh", "2025-01-02T00:00:00")
    assert online_amounts(repo)[0] == 11.0  # the June rows were never loaded


def test_day_43_a_short_ttl_loads_nothing_from_old_data(repo):
    source = (repo.path / "features.py").read_text()
    repo.write("features.py", source.replace("=3650)", "=30)"))
    repo.run("feast", "apply")
    repo.run("bash", "materialize.sh", "2024-02-01T00:00:00")
    assert online_amounts(repo) == [None] * 5


def test_day_43_apply_runs_every_python_file(repo):
    repo.write("notes.py", "raise RuntimeError('imported by feast apply')\n")
    assert "imported by feast apply" in repo.run("feast", "apply", ok=False)
