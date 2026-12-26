"""Fraud API with a per-client rate limit and Prometheus metrics."""

import os

import joblib
import redis
from flask import Flask, jsonify, request
from prometheus_flask_exporter import PrometheusMetrics

FEATURES = ("amount", "hour", "num_tx_past_day")
LIMIT = int(os.getenv("RATE_LIMIT", "1000"))
WINDOW_SECONDS = 60

app = Flask(__name__)
PrometheusMetrics(app)  # adds /metrics
model = joblib.load("model.pkl")
store = redis.Redis(host=os.getenv("REDIS_HOST", "redis"))


def too_many_requests(client: str) -> bool:
    key = f"rate:{client}"
    # Both commands in one step: a counter without an expiry never resets.
    count, _ = store.pipeline().incr(key).expire(key, WINDOW_SECONDS, nx=True).execute()
    return count > LIMIT


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.post("/predict")
def predict():
    if too_many_requests(request.headers.get("X-Real-IP", request.remote_addr)):
        return jsonify(error="too many requests"), 429
    data = request.get_json(silent=True) or {}
    if any(type(data.get(name)) not in (int, float) for name in FEATURES):
        return jsonify(error=f"numbers required: {', '.join(FEATURES)}"), 400
    prediction = model.predict([[data[name] for name in FEATURES]])[0]
    return jsonify(is_fraud=int(prediction))
