"""Create a made-up table of card payments for the DVC lessons.

Usage: python make_transactions.py OUTPUT.csv [--rows 2000] [--seed 1]
The same rows and seed always give exactly the same file.
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def make(rows: int, seed: int) -> pd.DataFrame:
    """Large payments late at night are more likely to be fraud."""
    rng = np.random.default_rng(seed)
    amount = rng.uniform(1, 4000, rows).round(2)
    hour = rng.integers(0, 24, rows)
    recent = rng.integers(0, 10, rows)
    night = (hour >= 22) | (hour < 6)
    risk = amount / 4000 + 0.3 * night + recent / 40 + rng.normal(0, 0.15, rows)
    table = pd.DataFrame(
        {
            "transaction_id": np.arange(1, rows + 1),
            "amount": amount,
            "hour": hour,
            "num_tx_past_day": recent,
            "is_fraud": (risk > 0.95).astype(int),
        }
    )
    # Real data is messy: lose the amount in about 2% of the rows.
    table.loc[rng.random(rows) < 0.02, "amount"] = np.nan
    return table


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--rows", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    make(args.rows, args.seed).to_csv(args.output, index=False)
    print(f"wrote {args.output} ({args.rows} rows)")
