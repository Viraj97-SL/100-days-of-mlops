"""Draw a confusion matrix for the trained model."""

import joblib
import matplotlib.pyplot as plt
from sklearn.metrics import ConfusionMatrixDisplay

from src.train import ARTIFACTS, load


def main():
    model = joblib.load(ARTIFACTS / "model.joblib")
    X, y = load("data/test.csv")
    ConfusionMatrixDisplay.from_estimator(
        model, X, y, display_labels=["genuine", "fraud"]
    )
    plt.savefig(ARTIFACTS / "confusion_matrix.png")
    print("wrote", ARTIFACTS / "confusion_matrix.png")


if __name__ == "__main__":
    main()
