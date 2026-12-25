"""Shared helpers: a tiny DVC project with stand-in scripts.

The lab's own Python scripts are not included in this repository. These
stand-ins write the same files, which is all the pipeline definitions need.
"""

import contextlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BIN = str(Path(sys.executable).parent)
ENV = {
    **os.environ,
    "PATH": BIN + os.pathsep + os.environ["PATH"],
    "DVC_NO_ANALYTICS": "1",
    "MLFLOW_DISABLE_TELEMETRY": "true",
    "GIT_AUTHOR_NAME": "test",
    "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "test",
    "GIT_COMMITTER_EMAIL": "test@example.com",
}

COPY = """
import pathlib, shutil
for out in {outs!r}:
    pathlib.Path(out).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy({src!r}, out)
"""
WRITE = """
import json, pathlib
for out in {outs!r}:
    pathlib.Path(out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(out).write_text(json.dumps({{"accuracy": 0.9, "f1_score": 0.8}}))
"""
# Copies its settings into the model, so new settings give a new model.
TRAIN = """
import json, pathlib, shutil
pathlib.Path("models").mkdir(exist_ok=True)
shutil.copy("params.yaml", "models/model.pkl")
pathlib.Path("metrics.json").write_text(json.dumps({"accuracy": 0.9, "f1_score": 0.8}))
"""


class Project:
    def __init__(self, path: Path):
        self.path = path

    def run(self, *cmd: str, ok: bool = True) -> str:
        result = subprocess.run(
            cmd, cwd=self.path, env=ENV, text=True, capture_output=True, timeout=120
        )
        output = result.stdout + result.stderr
        assert (result.returncode == 0) is ok, output
        return output

    def write(self, name: str, text: str) -> None:
        target = self.path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)

    def use(self, solution: str) -> None:
        shutil.copy(ROOT / solution, self.path)


@pytest.fixture
def project(tmp_path):
    """A Git and DVC repository with raw data and the Day 14-16 scripts."""
    repo = Project(tmp_path)
    repo.run("git", "init", "-q", "-b", "main")
    repo.run("dvc", "init", "-q")
    raw, clean = "data/raw/transactions.csv", "data/processed/clean_transactions.csv"
    splits = ["data/processed/train.csv", "data/processed/test.csv"]
    repo.write(raw, "amount,is_fraud\n10,0\n900,1\n")
    repo.write("src/data/process_data.py", COPY.format(src=raw, outs=[clean]))
    repo.write("src/data/split_data.py", COPY.format(src=clean, outs=splits))
    repo.write("src/models/train.py", TRAIN)
    return repo


class Workspace(Project):
    """A folder with fraud data and its own empty MLflow database."""

    def script(self, solution: str, *args: str, ok: bool = True) -> str:
        return self.run(sys.executable, str(ROOT / solution), *args, ok=ok)

    def script_with(self, solution: str, old: str, new: str, ok: bool) -> str:
        """Run a solution with a bug put back in."""
        source = (ROOT / solution).read_text()
        assert old in source, f"{old!r} not found in {solution}"
        self.write("broken.py", source.replace(old, new))
        return self.run(sys.executable, "broken.py", ok=ok)

    def runs(self, experiment: str):
        import mlflow

        return mlflow.search_runs(experiment_names=[experiment])


@pytest.fixture(scope="session")
def empty_mlflow_db(tmp_path_factory):
    """Creating the database is slow, so do it once and copy it."""
    pytest.importorskip("mlflow")
    from mlflow import MlflowClient

    path = tmp_path_factory.mktemp("mlflow") / "mlflow.db"
    # MLflow stores the default artifact folder relative to where this runs.
    with contextlib.chdir(path.parent):
        MlflowClient(tracking_uri=f"sqlite:///{path}").search_experiments()
    return path


@pytest.fixture
def workspace(tmp_path, empty_mlflow_db, monkeypatch):
    import mlflow
    import numpy as np
    import pandas as pd

    shutil.copy(empty_mlflow_db, tmp_path / "mlflow.db")
    uri = f"sqlite:///{tmp_path / 'mlflow.db'}"
    monkeypatch.chdir(tmp_path)
    monkeypatch.setitem(ENV, "MLFLOW_TRACKING_URI", uri)
    mlflow.set_tracking_uri(uri)
    mlflow.set_registry_uri(uri)

    rng = np.random.default_rng(0)
    amount, hour = rng.uniform(1, 1000, 200).round(2), rng.integers(0, 24, 200)
    risk = amount / 1000 + rng.normal(0, 0.2, 200)
    data = pd.DataFrame(
        {
            "amount": amount,
            "hour": hour,
            "num_tx_past_day": rng.integers(0, 20, 200),
            "is_fraud": (risk > 0.7).astype(int),
        }
    )
    for name in ("data/train.csv", "data/test.csv", "data/raw/train.csv"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        data.to_csv(tmp_path / name, index=False)

    yield Workspace(tmp_path)
    mlflow.set_tracking_uri(None)
    mlflow.set_registry_uri(None)
