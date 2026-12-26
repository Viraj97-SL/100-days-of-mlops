"""Score one transaction over HTTP with Flask."""

import os

import joblib
from flask import Flask, jsonify, request

FEATURES = ("amount", "hour", "num_tx_past_day")

app = Flask(__name__)
model = joblib.load(os.getenv("MODEL_PATH", "model.pkl"))


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.post("/predict")
def predict():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="send a JSON object"), 400
    bad = [name for name in FEATURES if type(data.get(name)) not in (int, float)]
    if bad:
        return jsonify(error=f"missing or not a number: {', '.join(bad)}"), 400

    prediction = model.predict([[data[name] for name in FEATURES]])[0]
    return jsonify(is_fraud=int(prediction))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8085)
