"""Turn raw transactions into a clean file."""

from pathlib import Path

raw = [("10.50", 0), ("", 0), ("3200.00", 1)]
clean = [f"{amount},{label}" for amount, label in raw if amount]

path = Path("data/processed/clean.csv")
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text("amount,is_fraud\n" + "\n".join(clean) + "\n")
print(f"processed {len(clean)} rows")
