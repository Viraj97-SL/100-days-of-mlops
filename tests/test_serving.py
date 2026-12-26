"""Test the serving solutions without starting real servers."""

import importlib.util
import time
from collections import Counter

import pytest
from conftest import ROOT

joblib = pytest.importorskip("joblib")
pytest.importorskip("flask")

LABS = ROOT / "07-serving"
SAFE = {"amount": 25.5, "hour": 10, "num_tx_past_day": 1}
FRAUD = {"amount": 3200, "hour": 23, "num_tx_past_day": 5}


def load(path):
    spec = importlib.util.spec_from_file_location("lab_module", LABS / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def model_dir(tmp_path, monkeypatch):
    from sklearn.ensemble import RandomForestClassifier

    safe = [[20, 10, 1], [35, 11, 2], [80, 9, 1], [120, 16, 3], [200, 13, 2]]
    fraud = [[2500, 23, 8], [3000, 2, 9], [3200, 23, 5], [3500, 1, 7], [4000, 3, 6]]
    model = RandomForestClassifier(n_estimators=10, random_state=42)
    model.fit(safe + fraud, [0] * 5 + [1] * 5)
    for name in ("model.pkl", "model_v1.pkl", "model_v2.pkl"):
        joblib.dump(model, tmp_path / name)
    monkeypatch.setenv("MODEL_PATH", str(tmp_path / "model.pkl"))
    monkeypatch.setenv("MODEL_DIR", str(tmp_path))
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_day_57_flask(model_dir):
    client = load("day-57-flask-api/solution/app.py").app.test_client()
    assert client.get("/health").json == {"status": "ok"}
    assert client.post("/predict", json=FRAUD).json == {"is_fraud": 1}
    assert client.post("/predict", json=SAFE).json == {"is_fraud": 0}
    # A misspelt field must be an error, not a silent zero.
    typo = client.post("/predict", json={"amonut": 3200, "hour": 23})
    assert typo.status_code == 400 and "amount" in typo.json["error"]
    assert client.post("/predict", data="not json").status_code == 400


def test_day_58_fastapi(model_dir):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    client = TestClient(load("day-58-fastapi/solution/app.py").app)
    assert client.post("/predict", json=FRAUD).json() == {"is_fraud": 1}
    assert client.post("/predict", json=SAFE).json() == {"is_fraud": 0}
    assert client.post("/predict", json=SAFE | {"hour": 25}).status_code == 422
    assert client.post("/predict", json={"amount": 5}).status_code == 422
    assert client.get("/docs").status_code == 200


def test_day_59_column_order_does_not_matter(model_dir):
    import pandas as pd

    batch = load("day-59-batch-predictions/solution/batch_predict.py")
    df = pd.DataFrame([FRAUD, SAFE])
    df[["num_tx_past_day", "amount", "hour"]].to_csv("input.csv", index=False)
    batch.main("model.pkl", "input.csv", "out.csv")
    out = pd.read_csv("out.csv")
    assert out["prediction"].tolist() == [1, 0]
    assert out["amount"].tolist() == [3200, 25.5]

    # Passing the columns as they come gives a wrong answer and no error.
    unsafe = joblib.load("model.pkl").predict(pd.read_csv("input.csv").to_numpy())
    assert unsafe.tolist() != [1, 0]


def test_day_60_bentoml(model_dir, monkeypatch):
    pytest.importorskip("bentoml")
    monkeypatch.setenv("BENTOML_HOME", str(model_dir / "bentoml"))
    import bentoml
    from starlette.testclient import TestClient

    bentoml.sklearn.save_model("fraud_detector", joblib.load("model.pkl"))
    service = load("day-60-bentoml/solution/service.py").FraudService
    with TestClient(service.to_asgi()) as client:
        assert client.post("/predict", json=FRAUD).json() == {"is_fraud": 1}
        assert client.post("/predict", json=SAFE).json() == {"is_fraud": 0}


def test_day_62_split_is_roughly_80_20(model_dir):
    module = load("day-62-ab-testing/solution/ab_server.py")
    module.random.seed(0)
    client = module.app.test_client()
    replies = [client.post("/predict", json=SAFE).json for _ in range(200)]
    counts = Counter(reply["model_version"] for reply in replies)
    assert 140 <= counts["v1"] <= 180
    assert all("is_fraud" in reply for reply in replies)


def test_day_63_result_states(model_dir, monkeypatch):
    fakeredis = pytest.importorskip("fakeredis")
    module = load("day-63-async-redis/solution/async_app.py")
    monkeypatch.setattr(module, "store", fakeredis.FakeRedis(decode_responses=True))
    client = module.app.test_client()

    def finished(payload):
        task_id = client.post("/predict-async", json=payload).json["task_id"]
        for _ in range(100):
            reply = client.get(f"/result/{task_id}").json
            if reply["status"] != "pending":
                assert 0 < module.store.ttl(f"result:{task_id}") <= 600
                return reply
            time.sleep(0.05)
        raise AssertionError("still pending")

    assert finished(FRAUD)["is_fraud"] == 1
    assert finished({"amount": 5, "hour": "noon"})["status"] == "failed"
    assert client.get("/result/never-existed").status_code == 404


def test_day_65_promotes_with_the_lab_settings():
    assert load("day-65-canary-rollout/solution/canary_deploy.py").rollout() == (
        "PROMOTED"
    )


def test_day_65_small_samples_make_bad_decisions():
    rollout = load("day-65-canary-rollout/solution/canary_deploy.py").rollout

    def promoted(error_rate, requests):
        results = [rollout(s, error_rate, requests) for s in range(500)]
        return results.count("PROMOTED") / len(results)

    # 100 requests per phase: about one healthy v2 in five is rolled back.
    assert 0.7 < promoted(0.02, 100) < 0.85
    # More requests make the decision reliable in both directions.
    assert promoted(0.02, 3000) > 0.95
    assert promoted(0.10, 3000) < 0.01
