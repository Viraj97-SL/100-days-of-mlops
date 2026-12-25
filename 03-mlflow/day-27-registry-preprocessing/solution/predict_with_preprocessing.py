"""Scale a batch of inputs, then score it with the registered champion."""

import os

import mlflow.pyfunc
import numpy as np
import pandas as pd

MODEL_URI = "models:/fraud-detector@champion"
INPUT_CSV = os.getenv("INPUT_CSV", "data/inputs.csv")
OUTPUT_CSV = os.getenv("OUTPUT_CSV", "predictions.csv")


class ScaledPredictor(mlflow.pyfunc.PythonModel):
    """Apply per-column scaling before calling the wrapped model."""

    def __init__(self, inner_model, mean, std):
        self.model = inner_model
        self.mean = mean
        self.std = std

    def predict(self, context, model_input, params=None):
        X = np.asarray(model_input, dtype=float)
        return self.model.predict((X - self.mean) / self.std)


def main() -> None:
    inner_model = mlflow.pyfunc.load_model(MODEL_URI)
    inputs = pd.read_csv(INPUT_CSV)

    # As in the lab: statistics come from this batch. See the production notes.
    mean = inputs.to_numpy().mean(axis=0)
    std = inputs.to_numpy().std(axis=0)
    std[std == 0] = 1.0

    predictor = ScaledPredictor(inner_model, mean, std)
    inputs["prediction"] = predictor.predict(None, inputs.to_numpy())
    inputs.to_csv(OUTPUT_CSV, index=False)


if __name__ == "__main__":
    main()
