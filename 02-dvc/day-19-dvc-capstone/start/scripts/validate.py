"""Check the raw data and write a report. It never stops the pipeline."""

import json
from pathlib import Path

import pandas as pd

COLUMNS = {"transaction_id", "amount", "hour", "num_tx_past_day", "is_fraud"}

rows = pd.read_csv("data/raw/data.csv")
problems = []
missing = sorted(COLUMNS - set(rows.columns))
if missing:
    problems.append(f"missing columns: {missing}")
else:
    if (rows["amount"] < 0).any():
        problems.append("negative amounts")
    if rows["is_fraud"].nunique() < 2:
        problems.append("only one class in is_fraud")

report = {"rows": len(rows), "valid": not problems, "problems": problems}
Path("reports").mkdir(exist_ok=True)
Path("reports/validation.json").write_text(json.dumps(report, indent=2) + "\n")
print(f"Validation: {len(rows)} rows, valid={report['valid']}")
