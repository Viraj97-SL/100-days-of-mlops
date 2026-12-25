"""Train so that the same code and data always give the same metrics."""

import json
import sys

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split

SEED = 42


def main(report_path: str) -> None:
    df = pd.read_csv("data/train.csv")
    X, y = df.drop(columns=["is_fraud"]), df["is_fraud"]

    # Both steps use randomness, so both need the seed.
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=SEED
    )
    model = RandomForestClassifier(n_estimators=100, max_depth=5, random_state=SEED)
    model.fit(X_train, y_train)

    preds = model.predict(X_test)
    metrics = {
        "accuracy": accuracy_score(y_test, preds),
        "f1_score": f1_score(y_test, preds),
        "feature_importances": model.feature_importances_.tolist(),
    }
    with open(report_path, "w") as f:
        json.dump(metrics, f, indent=2, sort_keys=True)


if __name__ == "__main__":
    main(sys.argv[1])
