"""Remember the alerts that Grafana sends."""

from flask import Flask, jsonify, request

app = Flask(__name__)
received = []


@app.post("/<channel>")
def receive(channel):
    received.append({"channel": channel, "alerts": request.get_json()["alerts"]})
    return "", 204


@app.get("/")
def show():
    return jsonify(received)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
