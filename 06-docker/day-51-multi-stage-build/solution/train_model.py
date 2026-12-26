"""Small stand-in trainer. The lab's own script is not included."""

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

df = pd.DataFrame(
    {
        "amount": [20, 35, 50, 80, 120, 200, 2500, 3000, 3500, 4000],
        "hour": [10, 11, 14, 9, 16, 13, 23, 2, 1, 3],
        "is_fraud": [0, 0, 0, 0, 0, 0, 1, 1, 1, 1],
    }
)
model = RandomForestClassifier(n_estimators=10, random_state=42)
model.fit(df[["amount", "hour"]].to_numpy(), df["is_fraud"])
joblib.dump(model, "model.pkl")
