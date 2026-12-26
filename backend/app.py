import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
from functools import wraps

import psycopg
from flask import Flask, g, jsonify, request
from flask_cors import CORS
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from psycopg.rows import dict_row
from werkzeug.security import check_password_hash, generate_password_hash
from waitress import serve

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024
CORS(
    app,
    resources={
        r"/api/*": {
            "allow_headers": ["Authorization", "Content-Type"],
            "origins": [
                origin.strip()
                for origin in os.environ.get(
                    "SMRITICARE_ALLOWED_ORIGINS", "null,http://localhost"
                ).split(",")
                if origin.strip()
            ]
        }
    },
)

DATABASE_URL = os.environ.get("DATABASE_URL", "")
SECRET_KEY = os.environ.get("SMRITICARE_SECRET_KEY", "")
OWNER_EMAIL = os.environ.get("SMRITICARE_OWNER_EMAIL", "").strip().lower()
OWNER_PASSWORD = os.environ.get("SMRITICARE_OWNER_PASSWORD", "")
TOKEN_MAX_AGE_SECONDS = 12 * 60 * 60
token_serializer = URLSafeTimedSerializer(SECRET_KEY) if SECRET_KEY else None


def get_db():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL must point to the private PostgreSQL database.")
    database_url = DATABASE_URL
    if database_url.startswith("postgres://"):
        database_url = "postgresql://" + database_url[len("postgres://") :]
    return psycopg.connect(database_url, row_factory=dict_row)


def init_db():
    if not SECRET_KEY:
        raise RuntimeError("SMRITICARE_SECRET_KEY must be configured.")
    if not OWNER_EMAIL or not OWNER_PASSWORD:
        raise RuntimeError("SMRITICARE_OWNER_EMAIL and SMRITICARE_OWNER_PASSWORD must be configured.")
    if len(OWNER_PASSWORD) < 12:
        raise RuntimeError("SMRITICARE_OWNER_PASSWORD must be at least 12 characters.")

    schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
    with open(schema_path, "r", encoding="utf-8") as schema_file:
        statements = [statement.strip() for statement in schema_file.read().split(";") if statement.strip()]

    with get_db() as conn:
        for statement in statements:
            conn.execute(statement)
        conn.execute(
            """
            INSERT INTO users (name, email, password_hash, role)
            VALUES (%s, %s, %s, 'App Creator')
            ON CONFLICT (email) DO UPDATE
            SET name = EXCLUDED.name, password_hash = EXCLUDED.password_hash, role = 'App Creator'
            """,
            ("SmritiCare Owner", OWNER_EMAIL, generate_password_hash(OWNER_PASSWORD)),
        )


def issue_token(user_id):
    return token_serializer.dumps({"user_id": user_id}, salt="smriticare-auth")


def require_auth(handler):
    @wraps(handler)
    def wrapped(*args, **kwargs):
        authorization = request.headers.get("Authorization", "")
        scheme, separator, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not separator or not token_serializer:
            return jsonify({"error": "Authentication required"}), 401
        try:
            payload = token_serializer.loads(token, salt="smriticare-auth", max_age=TOKEN_MAX_AGE_SECONDS)
        except (BadSignature, SignatureExpired):
            return jsonify({"error": "Session expired. Please sign in again."}), 401

        with get_db() as conn:
            user = conn.execute(
                "SELECT id, name, email, role FROM users WHERE id = %s",
                (payload.get("user_id"),),
            ).fetchone()
        if not user:
            return jsonify({"error": "Account not found"}), 401
        g.user = user
        return handler(*args, **kwargs)

    return wrapped


@app.route("/api/signup", methods=["POST"])
def signup():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    role = str(data.get("role", "Patient"))
    if not name or len(name) > 120 or not email or len(email) > 160:
        return jsonify({"error": "Enter a valid name and email address"}), 400
    if len(password) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 400
    if role not in ("Patient", "Caregiver", "Clinician"):
        return jsonify({"error": "Invalid account role"}), 400
    if email == OWNER_EMAIL:
        return jsonify({"error": "This email is reserved for the app owner"}), 409

    try:
        with get_db() as conn:
            user = conn.execute(
                """
                INSERT INTO users (name, email, password_hash, role)
                VALUES (%s, %s, %s, %s)
                RETURNING id, name, email, role
                """,
                (name, email, generate_password_hash(password), role),
            ).fetchone()
            conn.execute(
                """
                INSERT INTO login_audit_logs (user_id, email, role, status, ip_address)
                VALUES (%s, %s, %s, 'SUCCESS', %s)
                """,
                (user["id"], email, role, request.remote_addr),
            )
    except psycopg.errors.UniqueViolation:
        return jsonify({"error": "Email already exists"}), 409
    return jsonify({"user": user, "token": issue_token(user["id"])}), 201


@app.route("/api/health", methods=["GET"])
def health_check():
    try:
        with get_db() as conn:
            conn.execute("SELECT 1")
    except psycopg.Error:
        app.logger.exception("Database health check failed")
        return jsonify({"status": "unavailable"}), 503
    return jsonify({"status": "ok"})


@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    with get_db() as conn:
        user = conn.execute(
            "SELECT id, name, email, password_hash, role FROM users WHERE email = %s",
            (email,),
        ).fetchone()
        success = bool(user and check_password_hash(user["password_hash"], password))
        conn.execute(
            """
            INSERT INTO login_audit_logs (user_id, email, role, status, ip_address)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                user["id"] if success else None,
                email or "UNKNOWN",
                user["role"] if success else "UNKNOWN",
                "SUCCESS" if success else "FAILED",
                request.remote_addr,
            ),
        )
    if not success:
        return jsonify({"error": "Invalid email or password"}), 401
    public_user = {key: user[key] for key in ("id", "name", "email", "role")}
    return jsonify({"user": public_user, "token": issue_token(user["id"])})


@app.route("/api/state", methods=["GET", "PUT"])
@require_auth
def user_state():
    if request.method == "GET":
        with get_db() as conn:
            row = conn.execute(
                "SELECT state_json FROM app_state WHERE user_id = %s",
                (g.user["id"],),
            ).fetchone()
        return jsonify(json.loads(row["state_json"]) if row else {})

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "State must be a JSON object"}), 400
    for protected_key in ("users", "loginLogs", "currentUser"):
        data.pop(protected_key, None)
    state_json = json.dumps(data, ensure_ascii=False)
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO app_state (user_id, state_json, updated_at)
            VALUES (%s, %s, %s)
            ON CONFLICT (user_id) DO UPDATE
            SET state_json = EXCLUDED.state_json, updated_at = EXCLUDED.updated_at
            """,
            (g.user["id"], state_json, datetime.now(timezone.utc)),
        )
    return jsonify({"status": "saved"})


@app.route("/api/admin/login-logs", methods=["GET"])
@require_auth
def get_login_logs():
    if g.user["role"] != "App Creator":
        return jsonify({"error": "Owner access required"}), 403
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT l.email, l.role, l.status, l.ip_address, l.login_time,
                   COALESCE(u.name, 'Unknown') AS name
            FROM login_audit_logs l
            LEFT JOIN users u ON u.id = l.user_id
            ORDER BY l.login_time DESC
            LIMIT 100
            """
        ).fetchall()
    return jsonify(rows)


@app.route("/api/ai/chat", methods=["POST"])
@require_auth
def ai_chat():
    api_key = os.environ.get("GROQ_API_KEY", "")
    if not api_key:
        return jsonify({"error": "SmritiAI is not configured on the server yet"}), 503
    data = request.get_json(silent=True) or {}
    prompt = data.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 4000:
        return jsonify({"error": "Enter a message up to 4000 characters"}), 400

    groq_payload = json.dumps(
        {
            "model": os.environ.get("GROQ_MODEL", "openai/gpt-oss-20b"),
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are SmritiAI, a warm, concise care companion. Reply in the user's language. "
                        "Do not diagnose, prescribe, or change medication. Encourage the user to contact "
                        "their clinician for medical decisions and emergency services for urgent danger. "
                        "The user's question is the only personal context provided; never claim access to "
                        "their account, location, medicines, or records."
                    ),
                },
                {"role": "user", "content": prompt.strip()},
            ],
            "temperature": 0.3,
            "max_completion_tokens": 500,
        }
    ).encode("utf-8")
    groq_request = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=groq_payload,
        headers={
            "Authorization": "Bearer " + api_key,
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(groq_request, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        app.logger.error("Groq request failed with HTTP %s", error.code)
        return jsonify({"error": "SmritiAI could not answer right now"}), 502
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        app.logger.exception("Groq request failed")
        return jsonify({"error": "SmritiAI could not connect right now"}), 502

    try:
        answer = result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        app.logger.error("Groq returned an unexpected response shape")
        return jsonify({"error": "SmritiAI returned an invalid response"}), 502
    return jsonify({"reply": answer})


if __name__ == "__main__":
    init_db()
    serve(app, host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
