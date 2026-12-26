"""Check that the raw file has arrived and can be read."""

import pandas as pd

rows = pd.read_csv("data/raw/data.csv")
print(f"Data ingested successfully: {len(rows)} rows, {len(rows.columns)} columns")
