"""Small stand-in trainer. The lab's own script is not included."""

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

df = pd.DataFrame({"amount": np.linspace(10, 4000, 10), "is_fraud": [0] * 7 + [1] * 3})
model = RandomForestClassifier(n_estimators=10, random_state=42)
model.fit(df[["amount"]], df["is_fraud"])
joblib.dump(model, "model.pkl")
print("training accuracy:", model.score(df[["amount"]], df["is_fraud"]))
