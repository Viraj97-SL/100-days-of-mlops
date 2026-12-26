"""Stage 1: stop the pipeline if the data is not usable."""

import json
from pathlib import Path

import pandas as pd

EXPECTED = ["amount", "hour", "num_tx_past_day", "is_fraud"]

df = pd.read_csv("data/train.csv")
missing = [name for name in EXPECTED if name not in df.columns]
if missing:
    raise SystemExit(f"[validate] missing columns: {missing}")
if df[EXPECTED].isna().any().any():
    raise SystemExit("[validate] found empty values")

Path("reports").mkdir(exist_ok=True)
Path("reports/validation_status.json").write_text(json.dumps({"status": "ok"}))
print(f"[validate] ok, {len(df)} rows")
