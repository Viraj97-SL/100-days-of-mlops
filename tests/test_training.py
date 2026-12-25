"""Run the Training solutions, and put the original bugs back in."""

import json
import shutil

import pandas as pd
import pytest
import yaml
from conftest import ROOT

mlflow = pytest.importorskip("mlflow")

LABS = "04-training"


def use_config(workspace, solution):
    workspace.path.joinpath("configs").mkdir(exist_ok=True)
    shutil.copy(ROOT / solution, workspace.path / "configs")


def load_json(path):
    with open(path) as f:
        return json.load(f)


def test_day_31_trains_from_config(workspace):
    base = f"{LABS}/day-31-config-driven/solution"
    use_config(workspace, f"{base}/train_config.yaml")
    workspace.script(f"{base}/train.py")
    assert (workspace.path / "models/model.pkl").exists()
    (run,) = workspace.runs("fraud-detection").to_dict("records")
    assert run["params.n_estimators"] == "100"


def test_day_32_identical_only_with_both_seeds(workspace):
    script = f"{LABS}/day-32-reproducible-training/solution/train.py"
    for name in ("a.json", "b.json"):
        workspace.script(script, name)
    a, b = (workspace.path.joinpath(n).read_bytes() for n in ("a.json", "b.json"))
    assert a == b

    source = (ROOT / script).read_text()
    for step in ("test_size=0.2, random_state=SEED", "max_depth=5, random_state=SEED"):
        assert step in source
        workspace.write("broken.py", source.replace(step, step.split(",")[0]))
        for name in ("c.json", "d.json"):
            workspace.run("python", "broken.py", name)
        assert load_json("c.json") != load_json("d.json")


def test_day_33_writes_five_metrics_and_an_image(workspace):
    import joblib
    from sklearn.ensemble import RandomForestClassifier

    df = pd.read_csv("data/train.csv")
    model = RandomForestClassifier(max_depth=3, random_state=0)
    model.fit(df.drop(columns=["is_fraud"]), df["is_fraud"])
    workspace.path.joinpath("models").mkdir()
    joblib.dump(model, "models/model.pkl")

    workspace.script(f"{LABS}/day-33-evaluation-report/solution/evaluate.py")
    expected = {"accuracy", "precision", "recall", "f1_score", "auc_roc"}
    assert load_json("reports/metrics.json").keys() == expected
    assert (workspace.path / "reports/confusion_matrix.png").stat().st_size > 0


def test_day_34_logs_five_folds_under_one_parent(workspace):
    workspace.script(f"{LABS}/day-34-cross-validation/solution/cross_validate.py")
    runs = workspace.runs("fraud-detection-cv")
    parent = runs[runs["tags.mlflow.runName"] == "cv-parent"].iloc[0]
    children = runs[runs["tags.mlflow.parentRunId"] == parent["run_id"]]
    assert len(children) == 5
    report = load_json("reports/cv_results.json")
    assert len(report["folds"]) == 5
    assert report["mean_f1"] == pytest.approx(children["metrics.f1"].mean())


def test_day_35_direction_decides_best_or_worst(workspace, monkeypatch):
    from conftest import ENV

    monkeypatch.setitem(ENV, "N_TRIALS", "5")
    script = f"{LABS}/day-35-optuna-tuning/solution/tune.py"

    def saved_and_scores():
        with open("configs/best_params.yaml") as f:
            saved = yaml.safe_load(f)
        runs = workspace.runs("hyperopt-tuning").head(5)
        match = (runs["params.n_estimators"] == str(saved["n_estimators"])) & (
            runs["params.max_depth"] == str(saved["max_depth"])
        )
        scores = runs["metrics.f1_score"]
        return scores[match].iloc[0], scores

    workspace.script(script)
    chosen, scores = saved_and_scores()
    assert chosen == scores.max()

    workspace.script_with(script, '"maximize"', '"minimize"', ok=True)
    chosen, scores = saved_and_scores()
    assert chosen == scores.min() < scores.max()


def test_day_36_names_the_highest_f1(workspace):
    mlflow.set_experiment("bakeoff")
    scores = {
        "random_forest": 0.7,
        "gradient_boosting": 0.8,
        "logistic_regression": 0.6,
    }
    for name, f1 in scores.items():
        with mlflow.start_run(tags={"candidate": name}):
            mlflow.log_metric("f1_score", f1)
    workspace.script(f"{LABS}/day-36-model-bakeoff/solution/bakeoff.py")
    report = load_json("reports/winner.json")
    assert report.keys() == {"model_type", "run_id", "f1_score"}
    assert report["model_type"] == "gradient_boosting"


def test_day_37_stages_pass_their_output_on(workspace):
    base = f"{LABS}/day-37-pipeline-wiring/solution"
    use_config(workspace, f"{base}/pipeline_config.yaml")
    workspace.script(f"{base}/pipeline.py")

    def rows(path):
        return len(pd.read_csv(path))

    clean = rows("data/processed/train_clean.csv")
    assert rows("data/features/features.csv") == clean < rows("data/raw/train.csv")
    assert "amount_log" in pd.read_csv("data/features/test.csv")
    (run,) = workspace.runs("training-pipeline").to_dict("records")
    assert run["params.model_type"] == "RandomForestClassifier"
    assert {"metrics.accuracy", "metrics.f1", "metrics.roc_auc"} <= run.keys()

    # The original bug: wrong input, but the pipeline still reports success.
    workspace.script_with(
        f"{base}/pipeline.py",
        'config["data"]["processed_path"])  # was raw_path',
        'config["data"]["raw_path"])',
        ok=True,
    )
    assert rows("data/features/features.csv") != clean


def test_day_38_logs_both_settings_and_the_speedup(workspace):
    script = f"{LABS}/day-38-parallel-training/solution/train_parallel.py"
    workspace.script(script)
    runs = workspace.runs("parallel-training").set_index("tags.mlflow.runName")
    times = runs["metrics.training_time_seconds"]
    assert runs.loc["serial", "params.n_jobs"] == "1"
    assert runs.loc["parallel", "params.n_jobs"] == "-1"
    assert runs.loc["speedup-summary", "metrics.speedup"] == pytest.approx(
        times["serial"] / times["parallel"]
    )


def test_day_39_resume_matches_an_uninterrupted_run(workspace):
    torch = pytest.importorskip("torch")
    script = f"{LABS}/day-39-pytorch-checkpointing/solution/train_pytorch.py"
    workspace.script(script)
    names = {p.name for p in workspace.path.glob("checkpoints/*.pt")}
    assert names == {f"ckpt_epoch_{n}.pt" for n in (0, 10, 20)}
    full = torch.load("models/fraud_model.pt", weights_only=True)

    workspace.script(script, "--resume", "checkpoints/ckpt_epoch_10.pt")
    resumed = torch.load("models/fraud_model.pt", weights_only=True)
    assert all(torch.equal(full[key], resumed[key]) for key in full)


VALIDATE = """
import json, pathlib
pathlib.Path("reports").mkdir(exist_ok=True)
pathlib.Path("reports/validation_status.json").write_text(json.dumps({"status": "ok"}))
"""
TUNE = """
import mlflow
from sklearn.dummy import DummyClassifier
mlflow.set_experiment("fraud-detection-tuning")
for i in range(5):
    with mlflow.start_run(tags={"model_type": "random_forest"}):
        mlflow.log_params({"n_estimators": 50 + i, "max_depth": 3})
        mlflow.log_metric("f1_score", 0.5 + i / 100)
        model = DummyClassifier().fit([[0.0]], [0])
        mlflow.sklearn.log_model(model, name="model")
"""


def test_day_40_make_runs_all_five_stages(workspace):
    source = ROOT / LABS / "day-40-training-capstone/solution"
    shutil.copytree(source, workspace.path, dirs_exist_ok=True)
    workspace.write("src/validate_data.py", VALIDATE)
    workspace.write("src/tune.py", TUNE)
    workspace.run("make", "train-pipeline")

    report = load_json("reports/training_report.json")
    assert report["validation_status"] == "ok"
    assert report["best_params"]["n_estimators"] == "54"
    assert report["total_trials"] == 5
    client = mlflow.MlflowClient()
    assert client.get_model_version_by_alias("fraud-detector", "staging")

    # A report with no status must stop the pipeline.
    workspace.write("reports/validation_status.json", "{}")
    assert "KeyError: 'status'" in workspace.run("python", "src/report.py", ok=False)
