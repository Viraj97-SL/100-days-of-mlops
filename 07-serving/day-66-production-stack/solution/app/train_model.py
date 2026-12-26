"""Small stand-in trainer. The lab supplied its own model file."""

import joblib
from sklearn.ensemble import RandomForestClassifier

SAFE = [[20, 10, 1], [35, 11, 2], [80, 9, 1], [120, 16, 3], [200, 13, 2]]
FRAUD = [[2500, 23, 8], [3000, 2, 9], [3200, 23, 5], [3500, 1, 7], [4000, 3, 6]]

model = RandomForestClassifier(n_estimators=10, random_state=42)
model.fit(SAFE + FRAUD, [0] * len(SAFE) + [1] * len(FRAUD))
joblib.dump(model, "model.pkl")
