"""Check the CI/CD labs that only need Git."""

from conftest import ROOT, Project


def commit(repo, name, text):
    repo.write(name, text)
    repo.run("git", "add", ".")
    repo.run("git", "commit", "-qm", name)


def test_day_83_revert_then_merge_again(tmp_path):
    repo = Project(tmp_path)
    repo.run("git", "init", "-q", "-b", "main")
    commit(repo, "base.txt", "ok\n")
    repo.run("git", "checkout", "-q", "-b", "feature")
    commit(repo, "feature.txt", "bad\n")
    repo.run("git", "checkout", "-q", "main")
    repo.run("git", "merge", "-q", "--no-ff", "-m", "Merge feature", "feature")

    # A merge has two parents, so Git needs to know which side to keep.
    assert "-m option" in repo.run("git", "revert", "--no-edit", "HEAD", ok=False)
    repo.run("git", "revert", "--no-edit", "-m", "1", "HEAD")
    assert not (tmp_path / "feature.txt").exists()
    assert repo.run("git", "log", "-1", "--format=%s").startswith("Revert")

    # The trap: merging the same branch again brings nothing back.
    assert "Already up to date" in repo.run("git", "merge", "feature")
    assert not (tmp_path / "feature.txt").exists()


def test_day_78_matrix_covers_every_suite():
    import yaml

    path = ROOT / "09-ci-cd/day-78-test-matrix/solution/ci.yml"
    job = yaml.safe_load(path.read_text())["jobs"]["test"]
    suites = job["strategy"]["matrix"]["suite"]
    assert suites == ["train", "data_quality", "model_contract"]
    assert "tests/test_${{ matrix.suite }}.py" in job["steps"][-1]["run"]
