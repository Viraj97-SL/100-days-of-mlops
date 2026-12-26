"""Send 80% of requests to model v1 and 20% to v2."""

import os
import random

import joblib
from flask import Flask, jsonify, request

V1_SHARE = 0.8
FOLDER = os.getenv("MODEL_DIR", ".")

app = Flask(__name__)
models = {name: joblib.load(f"{FOLDER}/model_{name}.pkl") for name in ("v1", "v2")}


@app.post("/predict")
def predict():
    data = request.get_json()
    row = [[data["amount"], data["hour"], data["num_tx_past_day"]]]
    version = "v1" if random.random() < V1_SHARE else "v2"
    prediction = int(models[version].predict(row)[0])
    return jsonify(is_fraud=prediction, model_version=version)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8085)
