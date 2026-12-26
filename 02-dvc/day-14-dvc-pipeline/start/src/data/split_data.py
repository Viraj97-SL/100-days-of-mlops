"""Split the clean rows into 80% for training and 20% for testing."""

from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

FOLDER = Path("data/processed")

clean = pd.read_csv(FOLDER / "clean_transactions.csv")
train, test = train_test_split(
    clean, test_size=0.2, random_state=42, stratify=clean["is_fraud"]
)

train.to_csv(FOLDER / "train.csv", index=False)
test.to_csv(FOLDER / "test.csv", index=False)
print(f"Split into {len(train)} training and {len(test)} test rows")
