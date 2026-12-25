"""Run the DVC solutions end to end with stand-in scripts and data."""

import yaml
from conftest import COPY, TRAIN, WRITE

DVC = "02-dvc"
DATA = "data/raw/transactions.csv"


def test_day_11_untracked_file_stays_on_disk_and_in_history(project):
    project.run("git", "add", "-f", DATA)
    project.run("git", "commit", "-qm", "commit data by mistake")
    project.run("git", "rm", "--cached", "-q", DATA)
    project.run("dvc", "add", "-q", DATA)
    project.run("git", "add", f"{DATA}.dvc", "data/raw/.gitignore")
    project.run("git", "commit", "-qm", "Track transactions dataset with DVC")

    assert (project.path / DATA).exists()
    assert DATA not in project.run("git", "ls-files").split()
    # Untracking does not rewrite history: the old commit still has the data.
    assert "900,1" in project.run("git", "show", f"HEAD~1:{DATA}")


def test_days_12_and_13_push_then_pull(project, tmp_path_factory):
    remote = tmp_path_factory.mktemp("remote")
    project.run("dvc", "remote", "add", "-q", "-d", "s3", str(remote))
    project.run("dvc", "add", "-q", DATA)
    project.run("dvc", "push", "-q")
    assert list((remote / "files" / "md5").rglob("*"))

    original = (project.path / DATA).read_bytes()
    (project.path / DATA).unlink()
    project.run("rm", "-rf", ".dvc/cache")
    project.run("dvc", "pull", "-q")
    assert (project.path / DATA).read_bytes() == original


def test_day_14_pipeline_runs_and_is_then_up_to_date(project):
    project.use(f"{DVC}/day-14-dvc-pipeline/solution/dvc.yaml")
    project.run("dvc", "repro")
    assert "up to date" in project.run("dvc", "status")


def test_day_14_wrong_dependency_name_fails(project):
    project.use(f"{DVC}/day-14-dvc-pipeline/solution/dvc.yaml")
    dvc_yaml = project.path / "dvc.yaml"
    spec = yaml.safe_load(dvc_yaml.read_text())
    spec["stages"]["split_data"]["deps"][0] = "data/processed/clean_transaction.csv"
    dvc_yaml.write_text(yaml.dump(spec))
    assert "clean_transaction.csv" in project.run("dvc", "repro", ok=False)


def test_days_15_and_16_params_and_metrics(project):
    project.use(f"{DVC}/day-16-dvc-metrics/solution/dvc.yaml")
    missing = project.run("dvc", "repro", ok=False)
    assert "'n_estimators' are missing from 'params.yaml'" in missing

    project.use(f"{DVC}/day-15-dvc-params/solution/params.yaml")
    project.run("dvc", "repro")
    assert "f1_score" in project.run("dvc", "metrics", "show")

    project.write("params.yaml", "n_estimators: 200\n")
    output = project.run("dvc", "repro")
    assert "Running stage 'train'" in output
    assert "Running stage 'process_data'" not in output
    lock = yaml.safe_load((project.path / "dvc.lock").read_text())
    params = lock["stages"]["train"]["params"]["params.yaml"]
    assert params == {"n_estimators": 200}


def test_day_18_switching_branches_restores_the_data(project):
    project.run("dvc", "add", "-q", DATA)
    project.run("git", "add", ".")
    project.run("git", "commit", "-qm", "v1")
    project.run("git", "tag", "v1.0")
    v1 = (project.path / DATA).read_text()

    project.run("git", "checkout", "-q", "-b", "v2-improved")
    (project.path / DATA).unlink()
    project.write(DATA, v1 + "50,0\n")
    project.run("dvc", "add", "-q", DATA)
    project.run("git", "commit", "-qam", "v2")
    assert project.run("git", "diff", "v1.0", "--", f"{DATA}.dvc")

    project.run("git", "checkout", "-q", "main")
    assert (project.path / DATA).read_text() != v1  # Git moved only the pointer
    project.run("dvc", "checkout", "-q")
    assert (project.path / DATA).read_text() == v1


def test_day_19_full_pipeline(project):
    raw, clean = "data/raw/data.csv", "data/processed/clean.csv"
    split, model = "data/processed/test_split.csv", "models/model.pkl"
    project.write(raw, "amount,is_fraud\n10,0\n")
    project.write("scripts/ingest.py", "print('ok')\n")
    project.write("scripts/validate.py", WRITE.format(outs=["reports/validation.json"]))
    project.write("scripts/preprocess.py", COPY.format(src=raw, outs=[clean]))
    project.write("scripts/train.py", TRAIN + COPY.format(src=clean, outs=[split]))
    project.write("scripts/evaluate.py", WRITE.format(outs=["reports/evaluation.json"]))
    settings = {"n_estimators": 100, "max_depth": 5, "test_size": 0.2}
    project.write("params.yaml", yaml.dump({**settings, "random_seed": 42}))
    project.use(f"{DVC}/day-19-dvc-capstone/solution/dvc.yaml")

    project.run("dvc", "repro")
    assert "up to date" in project.run("dvc", "status")
    assert (project.path / "reports/evaluation.json").exists()
    assert (project.path / model).exists()
