
"""Smriti backend: Flask + SQLAlchemy (SQLite by default, PostgreSQL via DATABASE_URL)."""
import os, datetime as dt, secrets, hmac, hashlib, re, math
from functools import wraps
from flask import Flask, request, jsonify, g, Response, send_from_directory, session, redirect
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from html import escape

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "sqlite:///smriti.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.getenv("COOKIE_SECURE") == "1"
app.config["PERMANENT_SESSION_LIFETIME"] = dt.timedelta(minutes=30)


def load_secret_key():
    configured = os.getenv("SECRET_KEY")
    if configured:
        if len(configured) < 32:
            raise RuntimeError("SECRET_KEY must contain at least 32 characters.")
        return configured
    os.makedirs(app.instance_path, exist_ok=True)
    path = os.path.join(app.instance_path, "secret_key")
    try:
        with open(path, "x", encoding="ascii") as key_file:
            key_file.write(secrets.token_urlsafe(48))
    except FileExistsError:
        pass
    with open(path, encoding="ascii") as key_file:
        generated = key_file.read().strip()
    if len(generated) < 32:
        raise RuntimeError("The stored secret key is invalid; remove instance/secret_key to regenerate it.")
    return generated


SECRET = load_secret_key()
ADMIN_KEY = os.getenv("ADMIN_KEY")
if ADMIN_KEY and len(ADMIN_KEY) < 32:
    raise RuntimeError("ADMIN_KEY must contain at least 32 characters.")
allowed_origins = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "").split(",") if origin.strip()]
if allowed_origins:
    CORS(app, resources={r"/api/*": {
        "origins": allowed_origins,
        "methods": ["GET", "POST"],
        "allow_headers": ["Content-Type", "Authorization", "X-Admin-Key"],
    }})
db = SQLAlchemy(app)
ser = URLSafeTimedSerializer(SECRET)


def now():
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "geolocation=(self), microphone=(self)"
    if request.path.startswith("/api/") or request.path.startswith("/admin"):
        response.headers["Cache-Control"] = "no-store"
    if request.is_secure:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


@app.get("/")
def home():
    return send_from_directory(app.root_path, "smriti-v2.html")


@app.get("/healthz")
def health_check():
    return jsonify(status="ok")


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(60), unique=True, nullable=False, index=True)
    name = db.Column(db.String(120))
    role = db.Column(db.String(20), nullable=False)          # patient | caregiver
    password_hash = db.Column(db.String(255), nullable=False)
    patient_username = db.Column(db.String(60))               # set for caregivers
    created_at = db.Column(db.DateTime, default=now)


class CaregiverInvite(db.Model):
    __tablename__ = "caregiver_invites"
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    code_hash = db.Column(db.String(64), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=now, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False, index=True)
    used_at = db.Column(db.DateTime)


class CaregiverLink(db.Model):
    __tablename__ = "caregiver_links"
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    caregiver_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=now, nullable=False)
    __table_args__ = (db.UniqueConstraint("patient_id", "caregiver_id"),)


class LoginEvent(db.Model):
    __tablename__ = "login_events"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(60), index=True)
    role = db.Column(db.String(20))
    success = db.Column(db.Boolean, nullable=False)
    ip = db.Column(db.String(64))
    user_agent = db.Column(db.String(300))
    created_at = db.Column(db.DateTime, default=now, index=True)


class Profile(db.Model):
    __tablename__ = "profiles"
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), primary_key=True)
    full_name = db.Column(db.String(120)); age = db.Column(db.Integer)
    home_address = db.Column(db.Text); emergency_name = db.Column(db.String(120))
    emergency_phone = db.Column(db.String(40)); conditions = db.Column(db.Text)
    updated_at = db.Column(db.DateTime, default=now, onupdate=now)


class Medicine(db.Model):
    __tablename__ = "medicines"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)
    name = db.Column(db.String(120)); dose = db.Column(db.String(120)); time_of_day = db.Column(db.String(5))


class Appointment(db.Model):
    __tablename__ = "appointments"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)
    doctor = db.Column(db.String(120)); specialization = db.Column(db.String(80))
    visit_date = db.Column(db.String(10)); visit_time = db.Column(db.String(5))


class GameSession(db.Model):
    __tablename__ = "game_sessions"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)
    game = db.Column(db.String(30)); played_at = db.Column(db.DateTime, index=True)
    accuracy = db.Column(db.Float); reaction_ms = db.Column(db.Integer)
    memory_span = db.Column(db.Integer); level = db.Column(db.Integer); duration_ms = db.Column(db.Integer)
    note = db.Column(db.String(120))                           # medicine name when game = 'medicine'
    __table_args__ = (db.UniqueConstraint("user_id", "played_at", "game"),)


class Location(db.Model):
    __tablename__ = "locations"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)
    lat = db.Column(db.Float); lng = db.Column(db.Float); recorded_at = db.Column(db.DateTime, index=True)


class Alert(db.Model):
    __tablename__ = "alerts"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)
    kind = db.Column(db.String(30)); created_at = db.Column(db.DateTime, index=True)
    __table_args__ = (db.UniqueConstraint("user_id", "kind", "created_at"),)


def ms(t):
    return dt.datetime.fromtimestamp(int(t) / 1000, tz=dt.timezone.utc).replace(tzinfo=None)


def valid_timestamp(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    latest = (now() + dt.timedelta(days=1) - dt.datetime(1970, 1, 1)).total_seconds() * 1000
    return 0 <= value <= latest and math.isfinite(value)


def valid_text(value, limit, required=False):
    return (isinstance(value, str) and 0 < len(value) <= limit) if required else (
        value is None or isinstance(value, str) and len(value) <= limit)


def valid_number(value, minimum, maximum):
    return value is None or (not isinstance(value, bool) and isinstance(value, (int, float))
                             and minimum <= value <= maximum and math.isfinite(value))


def auth(role=None):
    def deco(f):
        @wraps(f)
        def w(*a, **k):
            parts = request.headers.get("Authorization", "").split(" ", 1)
            if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1]:
                return jsonify(error="unauthorized"), 401
            try:
                uid = ser.loads(parts[1], max_age=60 * 60 * 24 * 7)["uid"]
            except (BadSignature, SignatureExpired):
                return jsonify(error="unauthorized"), 401
            g.user = db.session.get(User, uid)
            if not g.user or (role and g.user.role != role):
                return jsonify(error="forbidden"), 403
            return f(*a, **k)
        return w
    return deco


def json_object():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else None


def log_login(username, role, ok):
    db.session.add(LoginEvent(username=username, role=role, success=ok, ip=request.remote_addr,
                              user_agent=(request.headers.get("User-Agent") or "")[:300]))
    db.session.commit()


def caregiver_invite_for_code(code):
    if not isinstance(code, str) or not re.fullmatch(r"[0-9A-Fa-f]{12}", code.strip()):
        return None
    code_hash = hashlib.sha256(code.strip().upper().encode("ascii")).hexdigest()
    invite = CaregiverInvite.query.filter_by(code_hash=code_hash, used_at=None).filter(
        CaregiverInvite.expires_at > now()).first()
    if not invite:
        return None
    patient = db.session.get(User, invite.patient_id)
    if not patient or patient.role != "patient":
        return None
    return invite, patient


def consume_caregiver_invite(invite):
    return CaregiverInvite.query.filter_by(id=invite.id, used_at=None).filter(
        CaregiverInvite.expires_at > now()).update(
            {CaregiverInvite.used_at: now()}, synchronize_session=False)


@app.post("/api/signup")
def signup():
    d = json_object()
    if d is None:
        return jsonify(error="invalid"), 400
    username, password, role = d.get("username"), d.get("password"), d.get("role")
    name = d.get("name")
    if not isinstance(username, str) or not isinstance(password, str) or role not in ("patient", "caregiver"):
        return jsonify(error="invalid"), 400
    u = username.strip().lower()
    if not u or len(u) > 60 or len(password) < 8 or len(password) > 256:
        return jsonify(error="invalid"), 400
    if name is not None and (not isinstance(name, str) or len(name) > 120):
        return jsonify(error="invalid"), 400
    if User.query.filter_by(username=u).first():
        return jsonify(error="exists"), 409
    patient = None
    if role == "caregiver":
        redeemed = caregiver_invite_for_code(d.get("patient_code"))
        if not redeemed:
            return jsonify(error="invalid caregiver code"), 403
        invite, patient = redeemed
        used = consume_caregiver_invite(invite)
        if used != 1:
            db.session.rollback()
            return jsonify(error="invalid caregiver code"), 409
    user = User(username=u, name=(name or u).strip(), role=role,
                password_hash=generate_password_hash(password),
                patient_username=patient.username if patient else None)
    db.session.add(user)
    if patient:
        db.session.flush()
        db.session.add(CaregiverLink(patient_id=patient.id, caregiver_id=user.id))
    db.session.commit()
    return jsonify(ok=True), 201


@app.post("/api/login")
def login():
    d = json_object()
    if d is None or not isinstance(d.get("username"), str) or not isinstance(d.get("password"), str):
        return jsonify(error="invalid"), 400
    u, password = d["username"].strip().lower(), d["password"]
    if not u or len(u) > 60 or len(password) > 256:
        return jsonify(error="invalid"), 400
    user = User.query.filter_by(username=u).first()
    ok = bool(user and check_password_hash(user.password_hash, password))
    log_login(u, user.role if user else None, ok)          # every attempt is recorded
    if not ok:
        return jsonify(error="bad credentials"), 401
    return jsonify(token=ser.dumps({"uid": user.id}), role=user.role, name=user.name,
                   patient_username=user.patient_username)


@app.post("/api/caregiver-invite")
@auth("patient")
def caregiver_invite():
    CaregiverInvite.query.filter_by(patient_id=g.user.id, used_at=None).filter(
        CaregiverInvite.expires_at > now()).update(
            {CaregiverInvite.expires_at: now()}, synchronize_session=False)
    code = secrets.token_hex(6).upper()
    db.session.add(CaregiverInvite(
        patient_id=g.user.id,
        code_hash=hashlib.sha256(code.encode("ascii")).hexdigest(),
        expires_at=now() + dt.timedelta(minutes=10),
    ))
    db.session.commit()
    return jsonify(code=code, expires_minutes=10)


@app.post("/api/caregiver-link")
@auth("caregiver")
def caregiver_link():
    d = json_object()
    if d is None:
        return jsonify(error="invalid"), 400
    if CaregiverLink.query.filter_by(caregiver_id=g.user.id).first():
        return jsonify(error="caregiver already linked"), 409
    redeemed = caregiver_invite_for_code(d.get("patient_code"))
    if not redeemed:
        return jsonify(error="invalid caregiver code"), 403
    invite, patient = redeemed
    if consume_caregiver_invite(invite) != 1:
        db.session.rollback()
        return jsonify(error="invalid caregiver code"), 409
    g.user.patient_username = patient.username
    db.session.add(CaregiverLink(patient_id=patient.id, caregiver_id=g.user.id))
    db.session.commit()
    return jsonify(ok=True, patient_username=patient.username)


@app.post("/api/sync")
@auth("patient")
def sync():
    d, uid = json_object(), g.user.id
    if d is None:
        return jsonify(error="invalid"), 400
    p = d.get("profile", {})
    meds, appts, logs = d.get("meds", []), d.get("appts", []), d.get("logs", [])
    loc, al = d.get("loc"), d.get("alert")
    if not isinstance(p, dict) or not isinstance(meds, list) or len(meds) > 200 \
            or not isinstance(appts, list) or len(appts) > 200 \
            or not isinstance(logs, list) or len(logs) > 500:
        return jsonify(error="invalid"), 400
    if any(not valid_text(p.get(key), limit) for key, limit in (
            ("name", 120), ("home", 1000), ("ecn", 120), ("ecp", 40), ("cond", 2000))):
        return jsonify(error="invalid"), 400
    age = p.get("age")
    valid_age = age in (None, "") or (
        isinstance(age, int) and not isinstance(age, bool) and 0 <= age <= 130
    ) or (
        isinstance(age, str) and re.fullmatch(r"[0-9]{1,3}", age) is not None and int(age) <= 130
    )
    if not valid_age:
        return jsonify(error="invalid"), 400
    if any(not isinstance(m, dict) or not valid_text(m.get("name"), 120, True)
           or not valid_text(m.get("dose"), 120) or not valid_text(m.get("time"), 5)
           for m in meds):
        return jsonify(error="invalid"), 400
    if any(not isinstance(a, dict) or not valid_text(a.get("doc"), 120)
           or not valid_text(a.get("spec"), 80) or not valid_text(a.get("date"), 10)
           or not valid_text(a.get("time"), 5) for a in appts):
        return jsonify(error="invalid"), 400
    allowed_games = {"match", "react", "word", "path", "recall", "spot", "medicine"}
    if any(not isinstance(log, dict) or not isinstance(log.get("g"), str)
           or log.get("g") not in allowed_games
           or not valid_timestamp(log.get("t"))
           or not valid_number(log.get("acc"), 0, 1)
           or not valid_number(log.get("rt"), 0, 3600000)
           or not valid_number(log.get("span"), 0, 100)
           or not valid_number(log.get("lvl"), 1, 100000)
           or not valid_number(log.get("dur"), 0, 86400000)
           or not valid_text(log.get("note"), 120) for log in logs):
        return jsonify(error="invalid"), 400
    if loc is not None and (not isinstance(loc, dict)
            or not valid_number(loc.get("lat"), -90, 90)
            or not valid_number(loc.get("lng"), -180, 180)
            or loc.get("lat") is None or loc.get("lng") is None
            or not valid_timestamp(loc.get("t"))):
        return jsonify(error="invalid"), 400
    if al is not None and (not isinstance(al, dict) or al.get("type") != "lost"
                           or not valid_timestamp(al.get("t"))):
        return jsonify(error="invalid"), 400

    pr = db.session.get(Profile, uid) or Profile(user_id=uid)
    pr.full_name, pr.home_address = p.get("name"), p.get("home")
    pr.emergency_name, pr.emergency_phone, pr.conditions = p.get("ecn"), p.get("ecp"), p.get("cond")
    pr.age = int(age) if age not in (None, "") else None
    db.session.add(pr)
    Medicine.query.filter_by(user_id=uid).delete(); Appointment.query.filter_by(user_id=uid).delete()
    for m in meds:
        db.session.add(Medicine(user_id=uid, name=m.get("name"), dose=m.get("dose"), time_of_day=m.get("time")))
    for a in appts:
        db.session.add(Appointment(user_id=uid, doctor=a.get("doc"), specialization=a.get("spec"),
                                   visit_date=a.get("date"), visit_time=a.get("time")))
    for l in logs:
        when = ms(l["t"])
        if not GameSession.query.filter_by(user_id=uid, played_at=when, game=l["g"]).first():
            db.session.add(GameSession(user_id=uid, game=l["g"], played_at=when, accuracy=l.get("acc"),
                                       reaction_ms=l.get("rt"), memory_span=l.get("span"),
                                       level=l.get("lvl"), duration_ms=l.get("dur"), note=l.get("note")))
    if loc and not Location.query.filter_by(user_id=uid, recorded_at=ms(loc["t"])).first():
        db.session.add(Location(user_id=uid, lat=loc["lat"], lng=loc["lng"], recorded_at=ms(loc["t"])))
    if al and not Alert.query.filter_by(user_id=uid, kind=al["type"], created_at=ms(al["t"])).first():
        db.session.add(Alert(user_id=uid, kind=al["type"], created_at=ms(al["t"])))
    db.session.commit()
    return jsonify(ok=True)


@app.get("/api/patient/<username>")
@auth()
def patient_view(username):
    """Caregivers read their linked patient's latest data (role-based access)."""
    p = User.query.filter_by(username=username.lower(), role="patient").first_or_404()
    approved_link = CaregiverLink.query.filter_by(patient_id=p.id, caregiver_id=g.user.id).first()
    if g.user.id != p.id and not (g.user.role == "caregiver" and approved_link):
        return jsonify(error="forbidden"), 403
    last = Location.query.filter_by(user_id=p.id).order_by(Location.recorded_at.desc()).first()
    sess = GameSession.query.filter_by(user_id=p.id).order_by(GameSession.played_at.desc()).limit(50).all()
    alerts = Alert.query.filter_by(user_id=p.id).order_by(Alert.created_at.desc()).limit(10).all()
    return jsonify(
        location=last and {"lat": last.lat, "lng": last.lng, "at": last.recorded_at.isoformat() + "Z"},
        sessions=[{"game": s.game, "at": s.played_at.isoformat(), "accuracy": s.accuracy,
                   "reaction_ms": s.reaction_ms, "span": s.memory_span} for s in sess],
        alerts=[{"kind": a.kind, "at": a.created_at.isoformat()} for a in alerts])


def admin_only(f):
    @wraps(f)
    def w(*a, **k):
        key = request.headers.get("X-Admin-Key", "")
        if not ADMIN_KEY or not hmac.compare_digest(key.encode("utf-8"), ADMIN_KEY.encode("utf-8")):
            return Response("Forbidden", 403)
        return f(*a, **k)
    return w


@app.get("/api/admin/logins")
@admin_only
def admin_logins():
    rows = LoginEvent.query.order_by(LoginEvent.created_at.desc()).limit(500).all()
    return jsonify([{"username": r.username, "role": r.role, "success": r.success, "ip": r.ip,
                     "at": r.created_at.isoformat() + "Z"} for r in rows])


@app.route("/admin", methods=["GET", "POST"])
def admin_page():
    if not ADMIN_KEY:
        return Response("Admin access is not configured.", 503)
    if request.method == "POST":
        key = request.form.get("key", "")
        if not hmac.compare_digest(key.encode("utf-8"), ADMIN_KEY.encode("utf-8")):
            return Response("Forbidden", 403)
        session.clear()
        session["admin_authenticated"] = True
        return redirect("/admin")
    if not session.get("admin_authenticated"):
        return """<!doctype html><meta charset=utf-8><title>Smriti admin sign-in</title>
<meta name=viewport content="width=device-width,initial-scale=1">
<form method=post style="max-width:360px;margin:12vh auto;font:18px system-ui">
<h1>Smriti admin</h1><label for=key>Admin key</label>
<input id=key name=key type=password autocomplete=current-password required>
<button type=submit>Sign in</button></form>"""
    ev = LoginEvent.query.order_by(LoginEvent.created_at.desc()).limit(200).all()
    us = User.query.order_by(User.created_at.desc()).all()
    ok_n = LoginEvent.query.filter_by(success=True).count()
    bad_n = LoginEvent.query.filter_by(success=False).count()
    r1 = "".join(f"<tr><td>{r.created_at:%Y-%m-%d %H:%M:%S} UTC</td><td>{escape(r.username or '')}</td>"
                 f"<td>{r.role or '-'}</td><td>{'✅ success' if r.success else '❌ failed'}</td>"
                 f"<td>{escape(r.ip or '')}</td><td>{escape((r.user_agent or '')[:60])}</td></tr>" for r in ev)
    r2 = "".join(f"<tr><td>{escape(u.username)}</td><td>{escape(u.name or '')}</td><td>{u.role}</td>"
                 f"<td>{escape(u.patient_username or '-')}</td><td>{u.created_at:%Y-%m-%d %H:%M}</td></tr>" for u in us)
    return f"""<!doctype html><meta charset=utf-8><title>Smriti admin</title>
<style>body{{font:16px system-ui;margin:24px;background:#f1efff;color:#1e1b4b}}table{{border-collapse:collapse;width:100%;background:#fff;margin:12px 0 28px}}
td,th{{border:1px solid #ddd8fb;padding:8px;text-align:left}}th{{background:#5b3fd9;color:#fff}}</style>
<h1>Smriti sign-in monitor</h1><p>Successful logins: <b>{ok_n}</b> · Failed attempts: <b>{bad_n}</b> · Accounts: <b>{len(us)}</b></p>
<h2>Recent sign-ins</h2><table><tr><th>When</th><th>Username</th><th>Role</th><th>Result</th><th>IP</th><th>Device</th></tr>{r1}</table>
<h2>Registered accounts</h2><table><tr><th>Username</th><th>Name</th><th>Role</th><th>Linked patient</th><th>Created</th></tr>{r2}</table>"""


DOCTORS = [
    ("NIMHANS Neurology Department", "Neurologist", "Bengaluru, India", "08026995150",
     "https://www.nimhans.ac.in/departments/neurology", "department"),
    ("Dr. Kuldeep Shetty", "Neurologist", "Mazumdar Shaw Medical Centre, Bengaluru", "08067506836",
     "https://www.narayanahealth.org/ocaapp/doctors/bangalore/General-Neurology", "hospital appointments"),
    ("Dr. Vikram Huded", "Neurologist", "Mazumdar Shaw Medical Centre, Bengaluru", "08067506836",
     "https://www.narayanahealth.org/ocaapp/doctors/bangalore/General-Neurology", "hospital appointments"),
    ("Dr. Praveen Kumar S", "Neurologist", "Narayana Clinic, Jayanagar, Bengaluru", "08067506838",
     "https://www.narayanahealth.org/ocaapp/doctors/bangalore/General-Neurology", "hospital appointments"),
    ("Dr. Gopal Krishna Dash", "Neurologist", "Mazumdar Shaw Medical Centre, Bengaluru", "08067506836",
     "https://www.narayanahealth.org/ocaapp/doctors/bangalore/General-Neurology", "hospital appointments"),
]


@app.get("/api/doctors")
def doctors():
    return jsonify([{"name": n, "specialization": s, "city": c, "phone": p, "source": u,
                     "contact_type": t} for n, s, c, p, u, t in DOCTORS])


with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", 5058)), debug=False)
