"""Create data/transactions.parquet: 200 made-up payments from 2024."""

from pathlib import Path

import numpy as np
import pandas as pd


def main() -> None:
    rng = np.random.default_rng(42)
    start = pd.Timestamp("2024-01-01", tz="UTC")
    df = pd.DataFrame(
        {
            "customer_id": np.arange(200) % 50 + 1,
            "amount": rng.uniform(1, 4000, 200).round(2).astype("float32"),
            "hour": rng.integers(0, 24, 200),
            "num_tx_past_day": rng.integers(0, 10, 200),
            "is_fraud": rng.integers(0, 2, 200),
            "event_timestamp": start + pd.to_timedelta(np.arange(200), unit="h"),
        }
    )
    Path("data").mkdir(exist_ok=True)
    df.to_parquet("data/transactions.parquet")
    print(df.head(3).to_string())
    print(df.dtypes.to_string())


# Needed: `feast apply` imports every Python file in this folder.
if __name__ == "__main__":
    main()
