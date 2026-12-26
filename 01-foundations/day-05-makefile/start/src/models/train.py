"""Pretend to train: remember the average fraud amount."""

from pathlib import Path

rows = Path("data/processed/clean.csv").read_text().splitlines()[1:]
fraud = [float(row.split(",")[0]) for row in rows if row.endswith(",1")]
Path("models/model.txt").write_text(str(sum(fraud) / len(fraud)))
print("model saved")
