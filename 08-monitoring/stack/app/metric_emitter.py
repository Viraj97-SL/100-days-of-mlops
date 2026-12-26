"""Publish made-up model metrics for Prometheus to collect."""

import os
import random
import threading
import time

from flask import Flask
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

app = Flask(__name__)

# Create each metric once, here. Creating one inside the loop below would crash
# the thread on its second pass, and every value would silently stop changing.
REQUESTS = Counter("flask_http_request_total", "Requests", ["version"])
FRAUD_AMOUNT = Counter("fraud_amount_usd_total", "Fraud amount in USD", ["version"])
ACCURACY = Gauge("prediction_accuracy", "Rolling accuracy")
DRIFT = Gauge("data_drift_score", "Drift score (PSI) per feature", ["column"])
LATENCY = Histogram(
    "model_inference_duration_seconds",
    "Inference time",
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0),
)


def update() -> None:
    for version in ("v1", "v1", "v1", "v2"):  # v1 gets three times the traffic
        REQUESTS.labels(version).inc()
        FRAUD_AMOUNT.labels(version).inc(random.uniform(25, 250))
        LATENCY.observe(random.uniform(0.005, 0.15))
    accuracy = float(os.getenv("ACCURACY", "0.85"))
    ACCURACY.set(accuracy + random.uniform(-0.02, 0.02))
    for column in ("amount", "hour", "num_tx_past_day"):
        DRIFT.labels(column).set(random.uniform(0.05, 0.3))


def run_forever() -> None:
    while True:
        update()
        time.sleep(5)


@app.get("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


if __name__ == "__main__":
    threading.Thread(target=run_forever, daemon=True).start()
    app.run(host="0.0.0.0", port=5000)
