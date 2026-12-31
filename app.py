
from flask import Flask, request, jsonify, send_from_directory
from datetime import datetime, timezone
import json
import os
import uuid

app = Flask(__name__)

FILE = "responses.json"


# Serve HTML, CSS and JavaScript files
@app.route("/")
def home():
    return send_from_directory(".", "index.html")


@app.route("/<path:filename>")
def static_files(filename):
    allowed_files = ["style.css", "script.js"]

    if filename not in allowed_files:
        return "File not found", 404

    return send_from_directory(".", filename)


# Save anonymous awareness-test responses
@app.route("/submit", methods=["POST"])
def submit():

    data = request.get_json(silent=True)

    if not data or data.get("consent") is not True:
        return jsonify({
            "error": "Consent required"
        }), 400

    username = data.get("demo_username", "")

    if not isinstance(username, str):
        return jsonify({
            "error": "Invalid demo username"
        }), 400

    record = {
        "participant_id": str(uuid.uuid4())[:8],
        "demo_username": username[:50],
        "completed": bool(data.get("completed", False)),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

    try:
        if os.path.exists(FILE):
            with open(FILE, "r") as f:
                responses = json.load(f)
        else:
            responses = []

        responses.append(record)

        with open(FILE, "w") as f:
            json.dump(responses, f, indent=4)

    except (OSError, json.JSONDecodeError):
        return jsonify({
            "error": "Could not save response"
        }), 500

    return jsonify({
        "message": "Awareness test submitted successfully"
    })


# Backend status
@app.route("/status")
def status():
    return jsonify({
        "server": "running",
        "project": "Phishing Awareness Lab"
    })


if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
