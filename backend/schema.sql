-- SmritiCare SQL Schema (SQLite / PostgreSQL compatible)
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name VARCHAR(120) NOT NULL,
  email VARCHAR(160) UNIQUE NOT NULL,
  password_hash VARCHAR(256) NOT NULL,
  role VARCHAR(40) NOT NULL CHECK (role IN ('Patient', 'Caregiver', 'Clinician', 'App Creator')),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS login_audit_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER REFERENCES users(id),
  email VARCHAR(160) NOT NULL,
  role VARCHAR(40) NOT NULL,
  status VARCHAR(20) NOT NULL,
  ip_address VARCHAR(64),
  login_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS patient_profiles (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER REFERENCES users(id),
  full_name VARCHAR(120) NOT NULL,
  age INTEGER,
  blood_group VARCHAR(10),
  emergency_phone VARCHAR(30),
  home_address TEXT,
  home_lat DOUBLE PRECISION,
  home_lng DOUBLE PRECISION,
  safe_radius_m INTEGER DEFAULT 500,
  allergies TEXT,
  daily_routine TEXT
);

CREATE TABLE IF NOT EXISTS game_sessions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER REFERENCES users(id),
  domain VARCHAR(40) NOT NULL,
  game_title VARCHAR(80) NOT NULL,
  accuracy INTEGER NOT NULL,
  reaction_ms INTEGER NOT NULL,
  memory_span INTEGER NOT NULL,
  ai_level INTEGER NOT NULL,
  played_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS medications (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER REFERENCES users(id),
  pill_name VARCHAR(120) NOT NULL,
  dosage VARCHAR(60) NOT NULL,
  schedule_time VARCHAR(10) NOT NULL,
  instruction TEXT,
  taken_today BOOLEAN DEFAULT 0
);

CREATE TABLE IF NOT EXISTS doctors (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name VARCHAR(120) NOT NULL,
  specialization VARCHAR(80) NOT NULL,
  hospital VARCHAR(160),
  languages VARCHAR(120),
  availability VARCHAR(120)
);

CREATE TABLE IF NOT EXISTS appointments (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER REFERENCES users(id),
  doctor_id INTEGER REFERENCES doctors(id),
  appt_date VARCHAR(20) NOT NULL,
  appt_time VARCHAR(10) NOT NULL,
  reason TEXT,
  status VARCHAR(30) DEFAULT 'Scheduled'
);

CREATE TABLE IF NOT EXISTS caregiver_alerts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER REFERENCES users(id),
  severity VARCHAR(20) NOT NULL,
  title VARCHAR(160) NOT NULL,
  detail TEXT NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
