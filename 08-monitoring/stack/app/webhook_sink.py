"""Remember the alerts that Grafana sends."""

from flask import Flask, jsonify, request

app = Flask(__name__)
received = []


@app.post("/hook")
def hook():
    received.append(request.get_json())
    return "", 204


@app.get("/")
def show():
    return jsonify(received)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
