import os
import uuid
import hmac
from datetime import datetime, timezone
from functools import wraps

import psycopg
from flask import (
    Flask, request, jsonify, send_from_directory,
    Response, render_template_string
)

app = Flask(__name__)

DATABASE_URL = os.environ.get("DATABASE_URL")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")


def get_db_connection():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not configured")
    return psycopg.connect(DATABASE_URL)


def initialize_database():
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS awareness_responses (
                    id BIGSERIAL PRIMARY KEY,
                    participant_id TEXT NOT NULL,
                    demo_username TEXT NOT NULL,
                    completed BOOLEAN NOT NULL DEFAULT FALSE,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
            """)
        conn.commit()


# Create the table when the app starts.
initialize_database()


@app.route("/")
def home():
    return send_from_directory(".", "index.html")


@app.route("/<path:filename>")
def static_files(filename):
    if filename in ("style.css", "script.js"):
        return send_from_directory(".", filename)
    return "Not found", 404


@app.route("/submit", methods=["POST"])
def submit():
    data = request.get_json(silent=True) or {}

    # Consent is mandatory.
    if data.get("consent") is not True:
        return jsonify({
            "success": False,
            "message": "Consent is required."
        }), 400

    # Only a non-sensitive demo alias is accepted.
    demo_username = str(data.get("demo_username", "")).strip()

    if not demo_username:
        demo_username = "Anonymous participant"

    if len(demo_username) > 60:
        return jsonify({
            "success": False,
            "message": "Demo username is too long."
        }), 400

    completed = data.get("completed") is True
    participant_id = str(uuid.uuid4())

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO awareness_responses
                    (participant_id, demo_username, completed)
                    VALUES (%s, %s, %s)
                """, (participant_id, demo_username, completed))
            conn.commit()

        return jsonify({
            "success": True,
            "message": "Awareness test recorded.",
            "participant_id": participant_id
        })

    except Exception:
        app.logger.exception("Could not save awareness response")
        return jsonify({
            "success": False,
            "message": "Unable to save the response."
        }), 500


def admin_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not ADMIN_PASSWORD:
            return "Admin password is not configured.", 503

        auth = request.authorization

        if (
            not auth
            or not auth.password
            or not hmac.compare_digest(
                auth.password.encode("utf-8"),
                ADMIN_PASSWORD.encode("utf-8")
            )
        ):
            return Response(
                "Admin login required.",
                401,
                {"WWW-Authenticate": 'Basic realm="Awareness Admin"'}
            )

        return function(*args, **kwargs)

    return wrapper


@app.route("/admin")
@admin_required
def admin_dashboard():
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT participant_id, demo_username, completed, created_at
                    FROM awareness_responses
                    ORDER BY created_at DESC
                    LIMIT 200
                """)
                rows = cur.fetchall()

                cur.execute("""
                    SELECT COUNT(*),
                           COUNT(*) FILTER (WHERE completed = TRUE)
                    FROM awareness_responses
                """)
                total, completed_count = cur.fetchone()

        page = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Awareness Lab Dashboard</title>
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <style>
                body {
                    font-family: Arial, sans-serif;
                    background: #101827;
                    color: #f4f4f5;
                    margin: 0;
                    padding: 25px;
                }
                .container {
                    max-width: 1050px;
                    margin: auto;
                }
                .stats {
                    display: flex;
                    gap: 15px;
                    flex-wrap: wrap;
                    margin: 20px 0;
                }
                .card {
                    background: #1e293b;
                    padding: 20px;
                    border-radius: 10px;
                    min-width: 150px;
                }
                .number {
                    font-size: 28px;
                    font-weight: bold;
                    margin-top: 8px;
                }
                .table-wrap {
                    overflow-x: auto;
                }
                table {
                    width: 100%;
                    border-collapse: collapse;
                    background: #1e293b;
                }
                th, td {
                    padding: 12px;
                    text-align: left;
                    border-bottom: 1px solid #334155;
                }
                th { background: #273449; }
                .note {
                    color: #cbd5e1;
                    margin: 15px 0;
                }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>Awareness Lab Dashboard</h1>
                <p class="note">
                    Educational simulation records only.
                    No passwords or OTPs are collected.
                </p>

                <div class="stats">
                    <div class="card">
                        Total participants
                        <div class="number">{{ total }}</div>
                    </div>
                    <div class="card">
                        Completed tests
                        <div class="number">{{ completed_count }}</div>
                    </div>
                </div>

                <h2>Recent responses</h2>

                <div class="table-wrap">
                    <table>
                        <tr>
                            <th>Participant ID</th>
                            <th>Demo alias</th>
                            <th>Completed</th>
                            <th>Timestamp (UTC)</th>
                        </tr>

                        {% for row in rows %}
                        <tr>
                            <td>{{ row[0] }}</td>
                            <td>{{ row[1] }}</td>
                            <td>{{ "Yes" if row[2] else "No" }}</td>
                            <td>{{ row[3] }}</td>
                        </tr>
                        {% else %}
                        <tr>
                            <td colspan="4">No responses recorded yet.</td>
                        </tr>
                        {% endfor %}
                    </table>
                </div>
            </div>
        </body>
        </html>
        """

        return render_template_string(
            page,
            rows=rows,
            total=total,
            completed_count=completed_count
        )

    except Exception:
        app.logger.exception("Could not load admin dashboard")
        return "Unable to load dashboard.", 500


@app.route("/status")
def status():
    return jsonify({
        "status": "running",
        "database_configured": bool(DATABASE_URL)
    })


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
