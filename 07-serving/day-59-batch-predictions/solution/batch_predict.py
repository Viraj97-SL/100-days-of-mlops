"""Score every row of a CSV file."""

import sys

import joblib
import pandas as pd

FEATURES = ["amount", "hour", "num_tx_past_day"]


def main(model_path: str, input_csv: str, output_csv: str) -> None:
    model = joblib.load(model_path)
    df = pd.read_csv(input_csv)
    # Choose columns by name: the file's order may differ from training.
    df["prediction"] = model.predict(df[FEATURES].to_numpy()).astype(int)
    df.to_csv(output_csv, index=False)


if __name__ == "__main__":
    main(*sys.argv[1:4])
