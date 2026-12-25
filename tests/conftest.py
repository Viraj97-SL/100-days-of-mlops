"""Shared helpers: a tiny DVC project with stand-in scripts.

The lab's own Python scripts are not included in this repository. These
stand-ins write the same files, which is all the pipeline definitions need.
"""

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
