"""Run the MLflow solutions against a temporary database."""

import http.server
import threading

import pandas as pd
import pytest

mlflow = pytest.importorskip("mlflow")

LABS = "03-mlflow"


def add_run(experiment, name, f1, *, model=False):
    from sklearn.dummy import DummyClassifier

    mlflow.set_experiment(experiment)
    with mlflow.start_run(run_name=name) as run:
        mlflow.log_metric("f1_score", f1)
        if model:
            fitted = DummyClassifier().fit([[0.0]], [0])
            mlflow.sklearn.log_model(fitted, name="model")
    return run.info.run_id


def logged_models(experiment):
    experiment_id = mlflow.get_experiment_by_name(experiment).experiment_id
    return mlflow.search_logged_models([experiment_id], output_format="list")


def test_day_21_logs_params_metrics_and_model(workspace):
    workspace.script(f"{LABS}/day-21-log-experiment/solution/log_experiment.py")
    (run,) = workspace.runs("Default").to_dict("records")
    assert run["params.max_depth"] == "5"
    assert (run["metrics.accuracy"], run["metrics.f1_score"]) == (0.92, 0.89)
    assert len(logged_models("Default")) == 1


def test_day_22_is_safe_to_run_twice(workspace):
    script = f"{LABS}/day-22-organize-experiments/solution/create_experiments.py"
    workspace.script(script)
    workspace.script(script)
    fraud = mlflow.get_experiment_by_name("fraud-detection")
    churn = mlflow.get_experiment_by_name("churn-prediction")
    assert fraud.tags["team"] == "ml-platform"
    assert fraud.tags["mlflow.note.content"]
    assert churn.tags["team"] == "analytics"


def test_day_23_tags_only_the_best_and_the_weak(workspace):
    scores = {"best": 0.91, "second": 0.88, "edge": 0.75, "middle": 0.8, "weak": 0.6}
    for name, f1 in scores.items():
        add_run("fraud-detection", name, f1)
    workspace.script(f"{LABS}/day-23-triage-runs/solution/triage_runs.py")
    runs = workspace.runs("fraud-detection").set_index("tags.mlflow.runName")
    tags = runs["tags.review-status"].dropna().to_dict()
    assert tags == {"best": "shortlisted", "weak": "rejected"}


def test_day_24_autolog_records_defaults(workspace):
    workspace.script(f"{LABS}/day-24-autologging/solution/autolog_experiment.py")
    (run,) = workspace.runs("autolog-demo").to_dict("records")
    # solver and tol are never set in the script.
    assert {"params.C", "params.solver", "params.tol"} <= run.keys()


def test_day_25_versions_and_aliases(workspace):
    add_run("fraud-detection", "baseline", 0.80, model=True)
    add_run("fraud-detection", "improved", 0.89, model=True)
    workspace.script(f"{LABS}/day-25-model-registry/solution/register_models.py")
    client = mlflow.MlflowClient()
    get = client.get_model_version_by_alias
    assert str(get("fraud-detector", "challenger").version) == "1"
    assert str(get("fraud-detector", "champion").version) == "2"


def test_day_26_schema_rejects_a_missing_column(workspace):
    script = f"{LABS}/day-26-model-signature/solution/log_with_signature.py"
    workspace.script(script)
    (logged,) = logged_models("fraud-signature")
    model = mlflow.pyfunc.load_model(logged.model_uri)
    good = pd.DataFrame({"amount": [20.0], "num_txn": [3]})
    assert len(model.predict(good)) == 1
    with pytest.raises(mlflow.exceptions.MlflowException, match="num_txn"):
        model.predict(good.drop(columns=["num_txn"]))


def test_day_27_scores_every_row_but_depends_on_the_batch(workspace):
    from sklearn.linear_model import LogisticRegression

    model = LogisticRegression().fit([[-1.0], [-0.5], [0.5], [1.0]], [0, 0, 1, 1])
    mlflow.set_experiment("scaling")
    with mlflow.start_run():
        mlflow.sklearn.log_model(
            model, name="model", registered_model_name="fraud-detector"
        )
    mlflow.MlflowClient().set_registered_model_alias("fraud-detector", "champion", 1)
    base = f"{LABS}/day-27-registry-preprocessing/solution"

    def score(values):
        pd.DataFrame({"amount": values}).to_csv("data/inputs.csv", index=False)
        workspace.script(f"{base}/predict_with_preprocessing.py")
        return pd.read_csv("predictions.csv")["prediction"].tolist()

    first = score([100.0, 10.0, 20.0])
    second = score([100.0, 900.0, 950.0])
    assert len(first) == 3
    # The flaw described in the write-up: same transaction, different answer.
    assert first[0] != second[0]


def test_day_28_every_parameter_reaches_the_trainer(workspace):
    from conftest import ROOT

    project = str(ROOT / LABS / "day-28-mlflow-project/solution")
    base = ["mlflow", "run", project, "--experiment-name", "trainer"]
    missing = workspace.run(*base, "--env-manager=local", ok=False)
    assert "Could not find main among entry points" in missing

    base += ["-e", "train", "--env-manager=local"]
    workspace.run(*base, "-P", "n_estimators=20", "-P", "max_depth=10")
    (run,) = workspace.runs("trainer").to_dict("records")
    assert run["status"] == "FINISHED"
    assert (run["params.n_estimators"], run["params.max_depth"]) == ("20", "10")


@pytest.mark.parametrize(("status", "healthy"), [(200, True), (503, False)])
def test_day_30_monitor_exit_code(workspace, status, healthy):
    from conftest import ROOT

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(status)
            self.end_headers()

        def log_message(self, *args):
            pass

    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        script = ROOT / LABS / "day-30-serve-and-monitor/solution/monitor.sh"
        url = f"http://127.0.0.1:{server.server_port}/health"
        workspace.run("bash", str(script), url, ok=healthy)
        server.shutdown()


def test_day_73_promotes_only_a_better_model(workspace):
    from sklearn.dummy import DummyClassifier

    mlflow.set_experiment("retraining")
    for f1 in (0.71, 0.82, 0.82):
        with mlflow.start_run():
            mlflow.log_metric("f1_score", f1)
            mlflow.sklearn.log_model(
                DummyClassifier().fit([[0.0]], [0]),
                name="model",
                registered_model_name="fraud-detector",
            )
    client = mlflow.MlflowClient()
    client.set_registered_model_alias("fraud-detector", "production", "1")
    script = "08-monitoring/day-73-champion-challenger/solution/promote.py"

    assert "promoted v2" in workspace.script(script, "2")
    assert "kept v2" in workspace.script(script, "3")  # a tie is not a win
    alias = client.get_model_version_by_alias("fraud-detector", "production")
    assert str(alias.version) == "2"
