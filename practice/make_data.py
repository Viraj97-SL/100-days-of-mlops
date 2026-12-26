"""Create made-up fraud data, and two small models, for the lessons.

Usage: python make_data.py [folder]      (default: the current folder)
Needs: pip install pandas scikit-learn joblib
"""

import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

FEATURES = ["amount", "hour", "num_tx_past_day"]


def transactions(rows: int, seed: int) -> pd.DataFrame:
    """Large payments late at night are more likely to be fraud."""
    rng = np.random.default_rng(seed)
    amount = rng.uniform(1, 4000, rows).round(2)
    hour = rng.integers(0, 24, rows)
    recent = rng.integers(0, 10, rows)
    risk = amount / 4000 + 0.3 * ((hour >= 22) | (hour < 6)) + recent / 40
    label = (risk + rng.normal(0, 0.15, rows) > 0.95).astype(int)
    return pd.DataFrame(
        {"amount": amount, "hour": hour, "num_tx_past_day": recent, "is_fraud": label}
    )


def save(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    print(f"wrote {path} ({len(df)} rows)")


def main(folder: str) -> None:
    root = Path(folder)
    train, test = transactions(200, seed=1), transactions(40, seed=2)
    save(train, root / "data/train.csv")
    save(train, root / "data/raw/train.csv")
    save(test, root / "data/test.csv")
    save(test[FEATURES].head(10), root / "data/inputs.csv")

    X, y = train[FEATURES].to_numpy(), train["is_fraud"]
    (root / "models").mkdir(exist_ok=True)
    for name, trees in (("model", 100), ("model_v1", 10), ("model_v2", 50)):
        model = RandomForestClassifier(n_estimators=trees, max_depth=5, random_state=42)
        joblib.dump(model.fit(X, y), root / f"models/{name}.pkl")
        print(f"wrote {root / f'models/{name}.pkl'}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
