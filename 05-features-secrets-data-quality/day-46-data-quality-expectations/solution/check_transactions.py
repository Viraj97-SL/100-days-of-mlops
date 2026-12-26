"""Check a batch of transactions against the data contract.

Exits with 1 if any rule fails, so it can block a CI job.
"""

import argparse
import sys

import great_expectations as gx
import great_expectations.expectations as gxe
import pandas as pd

COLUMNS = ["amount", "hour", "num_tx_past_day", "is_fraud"]


def check(df: pd.DataFrame, min_amount: float):
    context = gx.get_context(mode="ephemeral")
    batch = (
        context.data_sources.add_pandas("transactions")
        .add_dataframe_asset("batch")
        .add_batch_definition_whole_dataframe("all")
        .get_batch({"dataframe": df})
    )
    suite = gx.ExpectationSuite(
        name="fraud_schema",
        expectations=[
            gxe.ExpectTableColumnsToMatchSet(column_set=COLUMNS),
            gxe.ExpectColumnValuesToBeBetween(column="amount", min_value=min_amount),
            gxe.ExpectColumnValuesToBeBetween(column="hour", min_value=0, max_value=23),
            gxe.ExpectColumnValuesToBeInSet(column="is_fraud", value_set=[0, 1]),
        ],
    )
    return batch.validate(suite)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("csv")
    parser.add_argument("--min-amount", type=float, default=0.0)
    args = parser.parse_args()

    result = check(pd.read_csv(args.csv), args.min_amount)
    for item in result.results:
        rule = item.expectation_config
        status = "PASS" if item.success else "FAIL"
        print(status, rule.type, rule.kwargs.get("column", ""))
        if not item.success:
            print("     found:", item.result.get("partial_unexpected_list"))
    sys.exit(0 if result.success else 1)


if __name__ == "__main__":
    main()
