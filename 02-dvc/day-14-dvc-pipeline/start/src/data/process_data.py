"""Remove rows that cannot be used for training."""

from pathlib import Path

import pandas as pd

RAW = Path("data/raw/transactions.csv")
CLEAN = Path("data/processed/clean_transactions.csv")

rows = pd.read_csv(RAW)
clean = rows.dropna().drop_duplicates(subset="transaction_id")

CLEAN.parent.mkdir(parents=True, exist_ok=True)
clean.to_csv(CLEAN, index=False)
print(f"Processed {len(rows)} rows, kept {len(clean)}")
