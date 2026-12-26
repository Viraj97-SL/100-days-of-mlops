"""Stand-in for the lab's three model services."""

import os

from flask import Flask, jsonify

app = Flask(__name__)


@app.post("/predict")
def predict():
    return jsonify(service=os.environ["SERVICE_NAME"])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
