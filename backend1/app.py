import os
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST
import psycopg2
from flask import Flask, request, jsonify
from werkzeug.security import generate_password_hash

app = Flask(__name__)
REQUESTS = Counter("http_requests_total", "Total HTTP requests", ["app", "method", "endpoint"])

@app.before_request
def count_request():
    REQUESTS.labels(app="backend1", method=request.method, endpoint=request.endpoint or "unknown").inc()

@app.route("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}

@app.route("/healthz")
def healthz():
    return jsonify({"status": "ok"}), 200

def get_db_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "db"),
        database=os.getenv("DB_NAME", "signup_login"),
        user=os.getenv("DB_USER", "appuser"),
        password=os.getenv("DB_PASSWORD"),
        port=5432
    )

@app.route("/signup", methods=["POST"])
def signup():
    data = request.get_json(silent=True) or {}

    username = data.get("username", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not username or not email or not password:
        return jsonify({"error": "All fields are required"}), 400

    if len(password) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 400

    password_hash = generate_password_hash(password)

    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute(
            """
            INSERT INTO users (username, email, password_hash)
            VALUES (%s, %s, %s)
            RETURNING id;
            """,
            (username, email, password_hash)
        )

        user_id = cur.fetchone()[0]
        conn.commit()
        cur.close()
        conn.close()

        return jsonify({"message": "Signup successful", "user_id": user_id}), 201

    except psycopg2.IntegrityError:
        if conn:
            conn.rollback()
            conn.close()
        return jsonify({"error": "Username or email already exists"}), 409

    except Exception:
        if conn:
            conn.rollback()
            conn.close()
        return jsonify({"error": "Database operation failed"}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
