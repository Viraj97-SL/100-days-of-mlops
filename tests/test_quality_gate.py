"""Run the Day 70 Evidently checks on good and bad batches."""

import pytest
from conftest import ROOT, Project

pytest.importorskip("evidently")

SCRIPT = str(ROOT / "08-monitoring/day-70-quality-gates/solution/quality_gate.py")


def batch(correct, missing=0, rows=100):
    lines = ["amount,is_fraud,prediction"]
    for i in range(rows):
        truth = i % 2
        prediction = truth if i < correct else 1 - truth
        lines.append(f"{'' if i < missing else i},{truth},{prediction}")
    return "\n".join(lines) + "\n"


@pytest.mark.parametrize(
    ("csv", "ok"),
    [
        (batch(correct=90, missing=3), True),
        (batch(correct=80), False),  # exactly 0.80 is not enough
        (batch(correct=90, missing=10), False),
    ],
)
def test_gate_exit_code(tmp_path, csv, ok):
    project = Project(tmp_path)
    project.write("batch.csv", csv)
    project.run("python", SCRIPT, "batch.csv", ok=ok)
