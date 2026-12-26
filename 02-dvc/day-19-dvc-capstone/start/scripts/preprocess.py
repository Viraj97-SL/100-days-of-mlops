"""Drop unusable rows and write the clean table."""

from pathlib import Path

import pandas as pd

rows = pd.read_csv("data/raw/data.csv")
clean = rows.dropna().drop_duplicates(subset="transaction_id")

Path("data/processed").mkdir(parents=True, exist_ok=True)
clean.to_csv("data/processed/clean.csv", index=False)
print(f"Preprocessed: {len(clean)} clean rows")
