"""Check a scored batch for missing values and accuracy with Evidently.

Exits with 1 if a check fails, so that a CI job stops.
"""

import sys

import pandas as pd
from evidently import DataDefinition, Dataset, Report
from evidently.core.datasets import BinaryClassification
from evidently.metrics import Accuracy, DatasetMissingValueCount
from evidently.tests import gt, lt

METRICS = [
    DatasetMissingValueCount(tests=[lt(10)]),
    Accuracy(tests=[gt(0.80)]),
]


def main(csv_path: str) -> int:
    definition = DataDefinition(
        classification=[
            BinaryClassification(target="is_fraud", prediction_labels="prediction")
        ]
    )
    batch = Dataset.from_pandas(pd.read_csv(csv_path), data_definition=definition)
    result = Report(METRICS, include_tests=True).run(batch, None)

    tests = result.dict()["tests"]
    failed = 0
    for test in tests:
        status = str(test["status"]).split(".")[-1]
        failed += status != "SUCCESS"
        print(status, test["name"])
    # No results at all must not count as a pass.
    return 1 if failed or len(tests) < len(METRICS) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
