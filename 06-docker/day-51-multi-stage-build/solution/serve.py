"""Small stand-in server. The lab's own script is not included."""

import joblib
from flask import Flask, jsonify, request

app = Flask(__name__)
model = joblib.load("model.pkl")


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.post("/predict")
def predict():
    data = request.get_json()
    prediction = model.predict([[data["amount"], data["hour"]]])[0]
    return jsonify(is_fraud=int(prediction))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
