"""Accept a request at once, score it in the background, store it in Redis."""

import json
import os
import threading
import uuid

import joblib
import redis
from flask import Flask, jsonify, request

RESULT_TTL_SECONDS = 600
FEATURES = ("amount", "hour", "num_tx_past_day")

app = Flask(__name__)
model = joblib.load(os.getenv("MODEL_PATH", "model.pkl"))
store = redis.Redis(host=os.getenv("REDIS_HOST", "localhost"), decode_responses=True)


def save(task_id: str, result: dict) -> None:
    store.set(f"result:{task_id}", json.dumps(result), ex=RESULT_TTL_SECONDS)


def run_prediction(task_id: str, features: list) -> None:
    try:
        prediction = int(model.predict([features])[0])
        save(task_id, {"status": "done", "is_fraud": prediction})
    except Exception:
        app.logger.exception("task %s failed", task_id)
        save(task_id, {"status": "failed"})


@app.post("/predict-async")
def predict_async():
    data = request.get_json()
    features = [data.get(name) for name in FEATURES]
    task_id = uuid.uuid4().hex
    save(task_id, {"status": "pending"})  # so an unknown ID can be told apart
    threading.Thread(
        target=run_prediction, args=(task_id, features), daemon=True
    ).start()
    return jsonify(task_id=task_id), 202


@app.get("/result/<task_id>")
def result(task_id):
    stored = store.get(f"result:{task_id}")
    if stored is None:
        return jsonify(task_id=task_id, status="unknown or expired"), 404
    return jsonify(task_id=task_id, **json.loads(stored))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8085)
