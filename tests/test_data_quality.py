"""Run the data contract against good, drifted and broken batches."""

import pytest
from conftest import ROOT, Project

pytest.importorskip("great_expectations")

SCRIPT = str(
    ROOT / "05-features-secrets-data-quality/day-46-data-quality-expectations"
    "/solution/check_transactions.py"
)
HEADER = "amount,hour,num_tx_past_day,is_fraud\n"
CLEAN = HEADER + "10.5,9,1,0\n3200,23,5,1\n"


@pytest.mark.parametrize(
    ("csv", "args", "ok"),
    [
        (CLEAN, [], True),
        (HEADER + "-347.22,9,1,0\n", [], False),  # the Day 47 refund
        (HEADER + "-347.22,9,1,0\n", ["--min-amount", "-1000"], True),
        (CLEAN, ["--min-amount", "1000"], False),  # the missing minus sign
        (HEADER + "10,25,1,0\n", [], False),
        (HEADER + "10,9,1,2\n", [], False),
        ("amount,hour,is_fraud\n10,9,0\n", [], False),
        # Range and set rules skip missing values, so this passes.
        (HEADER + ",9,1,0\n10,9,1,0\n", [], True),
    ],
)
def test_contract(tmp_path, csv, args, ok):
    project = Project(tmp_path)
    project.write("batch.csv", csv)
    project.run("python", SCRIPT, "batch.csv", *args, ok=ok)
