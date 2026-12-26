"""Check the Foundations solutions by running the real tools."""

import json
import shutil
import subprocess
import sys
import zipfile

import pytest
from conftest import ENV, ROOT

LABS = ROOT / "01-foundations"


def run(*cmd: str, cwd) -> str:
    result = subprocess.run(
        cmd, cwd=cwd, env=ENV, text=True, capture_output=True, timeout=120
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout


def test_day_02_config_values():
    from traitlets.config import Config

    config = Config()
    path = LABS / "day-02-jupyterlab-config/solution/jupyter_lab_config.py"
    exec(compile(path.read_text(), str(path), "exec"), {"get_config": lambda: config})
    assert config.ServerApp.ip == "0.0.0.0"
    assert config.ServerApp.port == 8888
    assert config.ServerApp.root_dir.endswith("/notebooks")


def test_day_05_all_runs_every_step_in_order():
    makefile = LABS / "day-05-makefile/solution/Makefile"
    steps = run("make", "-n", "-f", str(makefile), "all", cwd=LABS)
    expected = ["venv mlops-venv", "process_data.py", "train.py", "pytest tests/"]
    positions = [steps.index(step) for step in expected]
    assert positions == sorted(positions)


def test_day_06_config_fixes_messy_code(tmp_path):
    shutil.copy(LABS / "day-06-ruff-black/solution/pyproject.toml", tmp_path)
    (tmp_path / "src").mkdir()
    (tmp_path / "src/app.py").write_text("import sys\nimport os\nprint( os.sep )\n")
    run("ruff", "check", "src/", "--fix", "-q", cwd=tmp_path)
    run("black", "-q", "src/", cwd=tmp_path)
    run("ruff", "check", "src/", cwd=tmp_path)
    run("black", "--check", "src/", cwd=tmp_path)
    assert (tmp_path / "src/app.py").read_text() == "import os\n\nprint(os.sep)\n"


def test_day_07_builds_a_wheel_with_the_package_inside(tmp_path):
    shutil.copy(LABS / "day-07-python-package/solution/pyproject.toml", tmp_path)
    package = tmp_path / "src/fraud_detection"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("")
    run(sys.executable, "-m", "build", "--wheel", cwd=tmp_path)
    (wheel,) = (tmp_path / "dist").glob("fraud_detection-0.1.0-*.whl")
    assert "fraud_detection/__init__.py" in zipfile.ZipFile(wheel).namelist()


@pytest.mark.parametrize(
    ("framework", "package"),
    [("sklearn", "scikit-learn"), ("pytorch", "torch"), ("tensorflow", "tensorflow")],
)
def test_day_09_template_renders(tmp_path, framework, package):
    template = LABS / "day-09-cookiecutter/solution"
    options = ["project_name=churn-model", f"ml_framework={framework}"]
    run(
        "cookiecutter",
        str(template),
        "-o",
        str(tmp_path),
        "--no-input",
        *options,
        cwd=tmp_path,
    )
    project = tmp_path / "churn-model"
    assert (project / "requirements.txt").read_text().split() == [package]
    readme = (project / "README.md").read_text()
    assert "churn-model" in readme and "xFusionCorp" in readme
    assert all((project / d).is_dir() for d in ("data", "models", "src", "tests"))


def test_day_09_defaults():
    path = LABS / "day-09-cookiecutter/solution/cookiecutter.json"
    config = json.loads(path.read_text())
    assert config["ml_framework"] == ["sklearn", "pytorch", "tensorflow"]
    assert config["python_version"] == "3.11"
