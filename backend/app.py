import os
import sqlite3
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
CORS(app)
DB_PATH = os.environ.get("SMRITICARE_DB", "smriticare.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        with open(os.path.join(os.path.dirname(__file__), "schema.sql"), "r") as f:
            conn.executescript(f.read())

@app.route("/api/signup", methods=["POST"])
def signup():
    data = request.get_json() or {}
    pw_hash = generate_password_hash(data.get("password", ""))
    try:
        with get_db() as conn:
            cur = conn.execute(
                "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
                (data["name"], data["email"].lower(), pw_hash, data.get("role", "Patient"))
            )
            conn.commit()
            return jsonify({"status": "created", "user_id": cur.lastrowid}), 201
    except sqlite3.IntegrityError:
        return jsonify({"error": "Email already exists"}), 409

@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    email = data.get("email", "").lower()
    password = data.get("password", "")
    with get_db() as conn:
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if not user or not check_password_hash(user["password_hash"], password):
            conn.execute(
                "INSERT INTO login_audit_logs (email, role, status, ip_address) VALUES (?, ?, ?, ?)",
                (email, "UNKNOWN", "FAILED", request.remote_addr)
            )
            conn.commit()
            return jsonify({"error": "Invalid credentials"}), 401
        conn.execute(
            "INSERT INTO login_audit_logs (user_id, email, role, status, ip_address) VALUES (?, ?, ?, ?, ?)",
            (user["id"], user["email"], user["role"], "SUCCESS", request.remote_addr)
        )
        conn.commit()
        return jsonify({"message": "Login Successful!", "user": {"id": user["id"], "name": user["name"], "email": user["email"], "role": user["role"]}})

@app.route("/api/admin/login-logs", methods=["GET"])
def get_login_logs():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM login_audit_logs ORDER BY login_time DESC LIMIT 100").fetchall()
        return jsonify([dict(r) for r in rows])

@app.route("/api/games/session", methods=["POST"])
def save_game_session():
    data = request.get_json() or {}
    with get_db() as conn:
        conn.execute(
            "INSERT INTO game_sessions (user_id, domain, game_title, accuracy, reaction_ms, memory_span, ai_level) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (data.get("user_id", 1), data["domain"], data["game_title"], data["accuracy"], data["reaction_ms"], data["memory_span"], data["ai_level"])
        )
        conn.commit()
    return jsonify({"status": "saved", "synced_at": datetime.utcnow().isoformat()})

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
